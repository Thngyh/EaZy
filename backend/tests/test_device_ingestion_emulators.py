"""Emulator-backed v4-A replay and persistence tests (synthetic fixtures only)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from telemetry_support import Rig
from test_management_emulators import live  # noqa: F401

from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.telemetry.device_models import DeviceBatch
from eazy.telemetry.device_service import DeviceService
from eazy.telemetry.rtdb import RtdbProjection

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


def test_device_events_persist_deduplicate_and_revoke_in_firebase(live):  # noqa: F811
    _, repository, actors = live
    owner = actors["owner"][0]
    start = datetime.now(UTC).replace(microsecond=0) - timedelta(seconds=30)
    settings = Settings(
        _env_file=None,
        EAZY_ENV="test",
        EAZY_DEVICE_INGESTION=True,
        EAZY_DEVICE_OPERATOR_UIDS=owner,
    )
    projection = RtdbProjection(settings)
    rig = Rig(repository, projection, uid=owner, at=start)
    ingester = DeviceService(repository, projection, settings, clock=lambda: rig.at)
    operator = Principal(owner, Role.OWNER, int(rig.at.timestamp()))
    token = ingester.issue(operator, rig.device["id"])["credential"]
    binding = rig.point["active_binding_id"]
    first = {
        "sequence": 0,
        "measured_at": start.isoformat(),
        "clock_status": "RTC_OK",
        "uptime_ms": 5000,
        "sensor_status": "VALID",
        "measurements": {
            "voltage_v": "247",
            "current_a": "0.077",
            "power_w": "12.4",
            "cumulative_kwh": "0.123",
            "frequency_hz": "50",
            "power_factor": "0.65",
        },
    }
    sample = DeviceBatch.model_validate(
        {"schema_version": 1, "binding_id": binding, "energy_epoch": binding, "events": [first]}
    )
    with ThreadPoolExecutor(max_workers=3) as pool:
        qualities = [
            r["results"][0]["quality"]
            for r in pool.map(lambda _: ingester.ingest(token, sample), range(3))
        ]
    assert sorted(qualities) == ["ACCEPTED", "DUPLICATE", "DUPLICATE"]
    second = {
        "sequence": 1,
        "measured_at": (start + timedelta(seconds=5)).isoformat(),
        "clock_status": "RTC_OK",
        "uptime_ms": 10000,
        "sensor_status": "NO_DATA",
        "measurements": None,
    }
    rig.at += timedelta(seconds=6)
    assert (
        ingester.ingest(
            token,
            DeviceBatch.model_validate(
                {
                    "schema_version": 1,
                    "binding_id": binding,
                    "energy_epoch": binding,
                    "events": [second],
                }
            ),
        )["results"][0]["quality"]
        == "ACCEPTED"
    )
    assert len(rig.records("acceptedReadings")) == 1
    assert len(rig.records("energyCheckpoints")) == 1
    assert len(rig.records("deviceStatusEvents")) == 1
    assert len(rig.records("deviceEventReceipts")) == 2
    live_view = rig.telemetry.live(rig.owner, rig.point["id"])
    assert live_view["sensor_status"] == "NO_DATA"
    assert live_view["latest"]["provenance"] == "DEVICE_LAN"
    assert live_view["simulation"] is False
    assert projection.read(rig.point["id"], binding)["sequence"] == 0
    for collection in ("wallets", "walletOperations", "ledgerTransactions", "financialDecisions"):
        assert not rig.records(collection)
    ingester.revoke(operator, rig.device["id"])
    with pytest.raises(AppError) as failure:
        ingester.ingest(token, sample)
    assert failure.value.status == 401
