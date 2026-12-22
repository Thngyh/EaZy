"""Pilot transport provenance is not physical acceptance or pricing eligibility."""

from datetime import timedelta

import pytest
from device_support import batch, binding, event
from management_support import MemoryRepository
from pydantic import ValidationError
from telemetry_support import MemoryProjection, Rig
from test_alerts import policy

from eazy.alerts.service import AlertService
from eazy.domain import AppError
from eazy.telemetry.device_credentials import DeviceCredential, issue
from eazy.telemetry.device_models import DeviceBatch
from eazy.telemetry.device_service import DeviceTelemetryService
from eazy.telemetry.models import LiveView, UsageView


def pilot(synthetic=True):
    rig = Rig(MemoryRepository(), MemoryProjection())
    token = issue(
        rig.management, rig.owner, rig.device["id"], binding(rig), binding(rig), synthetic=synthetic
    )
    credential = DeviceCredential.parse(token.get_secret_value())
    return rig, credential, DeviceTelemetryService(rig.telemetry)


def ingest(rig, credential, service, *rows):
    return service.ingest(credential, DeviceBatch.model_validate(batch(rig, *rows)))


@pytest.mark.parametrize(
    "synthetic,expected", [(True, "SYNTHETIC_TEST"), (False, "UNVERIFIED_DEVICE")]
)
def test_origin_propagates_from_operator_binding_to_actual_models_and_aggregate(
    synthetic, expected
):
    rig, credential, service = pilot(synthetic)
    rig.at += timedelta(seconds=10)
    ack = ingest(rig, credential, service, event(rig, 0), event(rig, 1, energy="0.124"))
    assert [a.quality for a in ack.acks] == ["ACCEPTED", "ACCEPTED"]
    view = LiveView.model_validate(rig.telemetry.live(rig.owner, rig.point["id"]))
    assert view.data_origin == view.latest.data_origin == view.latest_event.data_origin == expected
    assert view.provenance == "PZEM_PILOT" and view.billing_eligible is False
    usage = UsageView.model_validate(
        rig.telemetry.usage(rig.owner, rig.point["id"], "hour", None, None, 50, None)
    )
    assert usage.data_origin == expected
    assert usage.items and all(row.data_origin == expected for row in usage.items)
    assert not rig.records("usageAggregates") and not rig.records("energyEpochs")
    for name in ("wallets", "walletOperations", "ledgerTransactions", "financialDecisions"):
        assert not rig.records(name)


def test_rotation_keeps_origin_and_cannot_relabel_existing_epoch():
    rig, old, service = pilot()
    token = issue(
        rig.management, rig.owner, rig.device["id"], binding(rig), binding(rig), synthetic=True
    )
    current = DeviceCredential.parse(token.get_secret_value())
    with pytest.raises(AppError, match="DEVICE_AUTH_REQUIRED"):
        ingest(rig, old, service, event(rig))
    with pytest.raises(AppError, match="PILOT_ORIGIN_IMMUTABLE"):
        issue(rig.management, rig.owner, rig.device["id"], binding(rig), binding(rig))
    assert ingest(rig, current, service, event(rig)).acks[0].quality == "ACCEPTED"
    assert rig.telemetry.live(rig.owner, rig.point["id"])["data_origin"] == "SYNTHETIC_TEST"


def test_untrusted_device_cannot_supply_own_origin_or_billing_eligibility():
    rig, _, _ = pilot()
    for field, value in [
        ("data_origin", "REAL_DEVICE"),
        ("billing_eligible", True),
        ("provenance", "LOCAL_SIMULATOR"),
    ]:
        with pytest.raises(ValidationError):
            DeviceBatch.model_validate(batch(rig, {**event(rig), field: value}))


def test_pilot_rules_use_pilot_epochs_and_status_blocks_old_consumption_alerts():
    rig, credential, service = pilot()
    alerts = AlertService(rig.repo, lambda: rig.at)
    alerts.configure(rig.owner, rig.point["id"], policy("HIGH_POWER", threshold="10"))
    rig.at += timedelta(seconds=5)
    ingest(rig, credential, service, event(rig))
    created = alerts.evaluate(rig.owner, rig.point["id"])["created"]
    assert len(created) == 1 and created[0]["data_origin"] == "SYNTHETIC_TEST"
    assert created[0]["provenance"] == "PZEM_PILOT"
    rig.at += timedelta(seconds=31)
    ingest(rig, credential, service, event(rig, 1, "NO_DATA", seconds=31))
    evaluated = alerts.evaluate(rig.owner, rig.point["id"])
    assert evaluated["evidence_status"] == "MISSING_OR_STALE" and evaluated["created"] == []
    live = rig.telemetry.live(rig.owner, rig.point["id"])
    assert live["latest"]["power_w"] == "12.4"
    assert live["latest_event"]["sensor_status"] == "NO_DATA"


def test_pilot_aggregate_never_relabels_mixed_synthetic_and_unverified_device_sources():
    rig, credential, service = pilot()
    ingest(rig, credential, service, event(rig))
    rig.at += timedelta(seconds=30)
    # End the previous binding before a new epoch; no event crosses its association.
    rig.point = rig.management.bind_device(rig.owner, rig.point["id"], None, rig.point["version"])
    rig.point = rig.management.bind_device(
        rig.owner, rig.point["id"], rig.device["id"], rig.point["version"]
    )
    token = issue(rig.management, rig.owner, rig.device["id"], binding(rig), binding(rig))
    current = DeviceCredential.parse(token.get_secret_value())
    rig.initial = rig.at
    ingest(rig, current, service, event(rig))
    usage = rig.telemetry.usage(rig.owner, rig.point["id"], "hour", None, None, 50, None)
    assert usage["data_origin"] == "MIXED_UNVERIFIED"
    assert all(r["data_origin"] == "MIXED_UNVERIFIED" for r in usage["items"])
    assert not rig.records("usageAggregates")


def test_untrusted_clock_event_does_not_reuse_old_reading_for_a_new_consumption_alert():
    rig, credential, service = pilot()
    alerts = AlertService(rig.repo, lambda: rig.at)
    alerts.configure(rig.owner, rig.point["id"], policy("HIGH_POWER", threshold="10"))
    ingest(rig, credential, service, event(rig))
    assert len(alerts.evaluate(rig.owner, rig.point["id"])["created"]) == 1
    rig.at += timedelta(seconds=31)
    ingest(rig, credential, service, event(rig, 1, clock_ok=False))
    evaluated = alerts.evaluate(rig.owner, rig.point["id"])
    assert evaluated["evidence_status"] == "MISSING_OR_STALE" and evaluated["created"] == []
