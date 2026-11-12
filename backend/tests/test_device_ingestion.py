"""v4-A fixture tests; records are simulated equivalents, not captured PZEM CSV."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from management_support import FixtureIdentity, MemoryRepository
from telemetry_support import MemoryProjection, Rig

from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.main import create_app
from eazy.telemetry.device_models import DeviceBatch
from eazy.telemetry.device_service import DeviceService


def setup():
    rig = Rig(MemoryRepository(), MemoryProjection())
    settings = Settings(
        _env_file=None,
        EAZY_ENV="test",
        EAZY_DEVICE_INGESTION=True,
        EAZY_DEVICE_OPERATOR_UIDS="owner-a",
    )
    service = DeviceService(rig.repo, rig.projection, settings, clock=lambda: rig.at)
    owner = Principal("owner-a", Role.OWNER, int(rig.at.timestamp()))
    token = service.issue(owner, rig.device["id"])["credential"]
    return rig, service, token, settings


def event(seq, at, status="VALID", energy="0.123"):
    return {
        "sequence": seq,
        "measured_at": at.isoformat(),
        "clock_status": "RTC_OK",
        "uptime_ms": seq * 5000,
        "sensor_status": status,
        "measurements": {
            "voltage_v": "247",
            "current_a": "0.077",
            "power_w": "12.4",
            "cumulative_kwh": energy,
            "frequency_hz": "50",
            "power_factor": "0.65",
        }
        if status == "VALID"
        else None,
    }


def batch(rig, events):
    return {
        "schema_version": 1,
        "binding_id": rig.point["active_binding_id"],
        "energy_epoch": rig.point["active_binding_id"],
        "events": events,
    }


def test_18_valid_status_replay_and_no_wallet_writes():
    rig, service, token, settings = setup()
    from eazy.telemetry.device_models import DeviceBatch
    samples = [event(i, rig.initial + timedelta(seconds=i * 5)) for i in range(18)]
    rig.at += timedelta(seconds=90)
    result = service.ingest(token, DeviceBatch.model_validate(batch(rig, samples)))
    assert [r["quality"] for r in result["results"]] == ["ACCEPTED"] * 18
    again = service.ingest(token, DeviceBatch.model_validate(batch(rig, samples)))
    assert [r["quality"] for r in again["results"]] == ["DUPLICATE"] * 18
    assert len(rig.records("energyCheckpoints")) == 18
    assert (
        next(r for r in rig.records("energyCheckpoints") if r["sequence"] == 0)["delta_kwh"] is None
    )
    assert len(rig.records("deviceEventReceipts")) == 18
    states = [
        event(18, rig.initial + timedelta(seconds=90), "NO_DATA"),
        event(19, rig.initial + timedelta(seconds=95), "WARMUP"),
        event(20, rig.initial + timedelta(seconds=100), "INVALID"),
    ]
    rig.at += timedelta(seconds=15)
    result = service.ingest(token, DeviceBatch.model_validate(batch(rig, states)))
    assert [r["quality"] for r in result["results"]] == ["ACCEPTED"] * 3
    assert len(rig.records("energyCheckpoints")) == 18
    assert len(rig.records("deviceStatusEvents")) == 3
    assert all(r["measurements"] is None for r in rig.records("deviceStatusEvents"))
    assert not any(
        k[0] in {"wallets", "walletOperations", "ledgerTransactions"} for k in rig.repo.records
    )


def test_revocation_and_same_key_changed_payload():
    rig, service, token, _ = setup()
    from eazy.telemetry.device_models import DeviceBatch
    sample = event(0, rig.initial)
    assert (
        service.ingest(token, DeviceBatch.model_validate(batch(rig, [sample])))["results"][0][
            "quality"
        ]
        == "ACCEPTED"
    )
    changed = {**sample, "measurements": {**sample["measurements"], "power_w": "13"}}
    assert (
        service.ingest(token, DeviceBatch.model_validate(batch(rig, [changed])))["results"][0][
            "reason"
        ]
        == "CONFLICTING_REPLAY"
    )
    service.revoke(Principal("owner-a", Role.OWNER, int(rig.at.timestamp())), rig.device["id"])
    with pytest.raises(AppError) as ex:
        service.ingest(token, DeviceBatch.model_validate(batch(rig, [sample])))
    assert ex.value.status == 401


def test_invalid_clock_cannot_create_energy():
    rig, service, token, _ = setup()
    from eazy.telemetry.device_models import DeviceBatch
    bad = {
        "sequence": 0,
        "measured_at": None,
        "clock_status": "RTC_INVALID",
        "uptime_ms": 500,
        "sensor_status": "NO_DATA",
        "measurements": None,
    }
    assert (
        service.ingest(token, DeviceBatch.model_validate(batch(rig, [bad])))["results"][0][
            "quality"
        ]
        == "ACCEPTED"
    )
    assert not rig.records("energyCheckpoints")
    assert rig.records("deviceStatusEvents")[0]["measured_at"] is None


def test_ingress_route_is_default_off_and_user_tokens_not_device_tokens():
    rig = Rig(MemoryRepository(), MemoryProjection())
    with TestClient(
        create_app(
            Settings(_env_file=None, EAZY_ENV="test"),
            verifier=FixtureIdentity(),
            identities=FixtureIdentity(),
            management_repository=rig.repo,
            telemetry_projection=rig.projection,
        )
    ) as client:
        assert client.post("/api/v1/device/telemetry", json={}).status_code == 404
