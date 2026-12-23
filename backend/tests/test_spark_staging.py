"""Spark local staging isolation and consent/delivery behavior with in-memory doubles."""

from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest
from cloud_support import clean_cloud_environment, staging_values
from management_support import MemoryRepository
from pydantic import ValidationError

from eazy.alerts.api import service as alerts_service
from eazy.config import SPARK_STAGING_PROJECT, Settings
from eazy.domain import Principal, Role
from eazy.notifications.events import emit, materialize
from eazy.notifications.push import PushWorker, register_device
from eazy.notifications.service import Notifications


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    clean_cloud_environment(monkeypatch)


def settings(**overrides):
    values = staging_values(
        FIREBASE_PROJECT_ID=SPARK_STAGING_PROJECT,
        EAZY_STAGING_PROJECT_ID=SPARK_STAGING_PROJECT,
        EAZY_RTDB_PROJECT_ID=SPARK_STAGING_PROJECT,
        EAZY_RUNTIME_SERVICE_ACCOUNT=f"eazy-spark-api@{SPARK_STAGING_PROJECT}.iam.gserviceaccount.com",
        EAZY_WEB_ORIGINS="https://192.168.0.2:18443",
        EAZY_SPARK_LOCAL=True,
        EAZY_ANALYSIS_ENABLED=True,
        EAZY_CONTROL_DEMO_ENABLED=True,
        EAZY_FINANCIAL_SIMULATION=True,
    )
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_spark_profile_is_pinned_and_retains_ordinary_staging_guards():
    config = settings()
    assert config.spark_local and config.is_staging and config.simulation_profile
    assert not config.use_emulators and not config.device_telemetry_enabled
    with pytest.raises(ValidationError):
        settings(EAZY_SPARK_LOCAL=False)
    with pytest.raises(ValidationError):
        settings(FIREBASE_PROJECT_ID="eazy-1d9af")
    with pytest.raises(ValidationError):
        settings(EAZY_USE_EMULATORS=True)
    with pytest.raises(ValidationError):
        settings(EAZY_DEVICE_TELEMETRY_ENABLED=True)
    with pytest.raises(ValidationError):
        settings(EAZY_WEB_ORIGINS="http://192.168.0.2:18443")


def test_spark_alerts_are_available_to_the_scoped_notification_overview():
    request = Mock()
    request.app.state.settings = settings()
    request.app.state.management_repository = MemoryRepository()
    assert alerts_service(request) is not None


def test_push_only_after_event_commit_and_user_consent():
    repository = MemoryRepository()
    owner = Principal("owner", Role.OWNER)
    other = Principal("other", Role.TENANT)
    now = datetime(2026, 12, 22, tzinfo=UTC)

    def clock():
        return now

    preference = Notifications(repository, clock=clock)
    sender = Mock(return_value="provider-message-id")
    worker = PushWorker(
        repository, lambda uid: owner.role if uid == owner.uid else None, sender, clock
    )
    register_device(repository, owner, "test-device-owner", True)
    repository.run(
        lambda tx: emit(
            tx, "e1", "JOIN_REQUEST", "Join request", now.isoformat(), recipient_uid=owner.uid
        )
    )
    assert worker.drain() == 0
    materialize(repository)
    assert worker.drain() == 0
    sender.assert_not_called()
    preference.push_preference(owner, True)
    register_device(repository, other, "test-device-other", True)
    repository.run(
        lambda tx: emit(
            tx, "e2", "LOW_CREDIT", "Low credit", now.isoformat(), recipient_uid=owner.uid
        )
    )
    materialize(repository)
    assert worker.drain() == 1
    sent_token, notification = sender.call_args.args
    assert sent_token == "test-device-owner"
    assert worker.drain() == 0
    row = next(
        row
        for row in preference.global_inbox(owner, 20, None)["items"]
        if row["id"] == notification
    )
    assert "push_delivered_devices" not in row and "token" not in row


def test_push_retries_and_reassignment_do_not_deliver_to_previous_owner():
    repository = MemoryRepository()
    owner = Principal("owner", Role.OWNER)
    other = Principal("other", Role.TENANT)
    now = datetime(2026, 12, 22, tzinfo=UTC)

    def clock():
        return now

    preference = Notifications(repository, clock=clock)
    preference.push_preference(owner, True)
    register_device(repository, owner, "test-device-owner", True)
    sender = Mock(side_effect=[RuntimeError("transient"), "provider-message-id"])
    worker = PushWorker(
        repository, lambda uid: owner.role if uid == owner.uid else None, sender, clock
    )
    repository.run(
        lambda tx: emit(
            tx, "e1", "LOW_CREDIT", "Low credit", now.isoformat(), recipient_uid=owner.uid
        )
    )
    materialize(repository)
    assert worker.drain() == 0
    assert worker.drain() == 0
    assert sender.call_count == 1
    now += timedelta(minutes=2)
    assert worker.drain() == 1
    assert sender.call_count == 2
    register_device(repository, other, "test-device-owner", True)
    repository.run(
        lambda tx: emit(
            tx, "e2", "LOW_CREDIT", "Low credit", now.isoformat(), recipient_uid=owner.uid
        )
    )
    materialize(repository)
    assert worker.drain() == 0
    assert sender.call_count == 2
