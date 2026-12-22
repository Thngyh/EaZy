"""Unapproved credit policy stays unimplemented; isolated presentation is testable."""

from copy import deepcopy

import pytest
from backend.tools.prepaid_demo_templates import seed_templates
from cloud_support import clean_cloud_environment, staging
from management_support import MemoryRepository
from telemetry_support import MemoryProjection, Rig

from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.notifications.service import Notifications


def test_local_credit_templates_match_inbox_are_idempotent_and_do_not_change_financial_records(
    monkeypatch,
):
    clean_cloud_environment(monkeypatch)
    rig = Rig(MemoryRepository(), MemoryProjection())
    point = rig.management.edit(
        rig.owner,
        "monitoring_point",
        rig.point["id"],
        {"prepaid_enabled": True},
        rig.point["version"],
    )
    config = Settings(_env_file=None, EAZY_ENV="test", EAZY_ANALYSIS_ENABLED=True)
    before = deepcopy(rig.repo.records)
    created = seed_templates(config, rig.repo, rig.owner, point["id"])
    assert len(created["created"]) == 2
    assert seed_templates(config, rig.repo, rig.owner, point["id"])["created"] == []
    rows = Notifications(rig.repo).list(rig.owner, point["id"], 20, None)["items"]
    assert {row["template_percent_label"] for row in rows} == {30, 10}
    assert all(
        row["credit_percent"] is None and row["reference_cycle"] == "UNAPPROVED_NOT_EVALUATED"
        for row in rows
    )
    assert all(
        row["automated_threshold_evaluated"] is False and row["channel"] == "MOCK_ONLY"
        for row in rows
    )
    assert all(rig.repo.records[key] == value for key, value in before.items())
    assert {key[0] for key in set(rig.repo.records) - set(before)} == {"notificationIntents"}
    with pytest.raises(AppError):
        seed_templates(config, rig.repo, Principal("other-owner", Role.OWNER), point["id"])


def test_template_operator_rejects_monitor_only_and_non_local_profiles_before_writes(monkeypatch):
    clean_cloud_environment(monkeypatch)
    rig = Rig(MemoryRepository(), MemoryProjection())
    config = Settings(_env_file=None, EAZY_ENV="test", EAZY_ANALYSIS_ENABLED=True)
    with pytest.raises(AppError):
        seed_templates(config, rig.repo, rig.owner, rig.point["id"])
    before = deepcopy(rig.repo.records)
    for invalid in [
        Settings(_env_file=None, EAZY_ENV="test"),
        config.model_copy(update={"project_id": "demo-other"}),
        staging(),
    ]:
        with pytest.raises(ValueError):
            seed_templates(invalid, rig.repo, rig.owner, rig.point["id"])
    assert rig.repo.records == before
