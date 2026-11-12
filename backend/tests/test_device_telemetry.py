from datetime import UTC, datetime, timedelta

import pytest
from device_support import PEER, URL, batch, binding, config, credentials, event
from fastapi.testclient import TestClient
from management_support import MemoryRepository
from telemetry_support import MemoryProjection, Rig

from eazy.domain import AppError, Principal, Role
from eazy.main import create_app
from eazy.pricing.service import PricingService
from eazy.telemetry.device_credentials import CREDENTIALS, issue, revoke
from eazy.telemetry.device_models import MAX_BODY_BYTES
from eazy.telemetry.device_service import DeviceTelemetryService
from eazy.telemetry.device_transport import pilot_address


@pytest.fixture
def pilot(monkeypatch):
    rig = Rig(MemoryRepository(), MemoryProjection())
    rig.at += timedelta(minutes=10)
    monkeypatch.setattr("eazy.telemetry.api.TelemetryService", lambda *_: rig.telemetry)
    app = create_app(
        config(),
        management_repository=rig.repo,
        telemetry_projection=rig.projection,
        device_peers=frozenset({PEER}),
    )
    with TestClient(app, base_url="https://testserver", client=(str(PEER), 1234)) as client:
        yield rig, client, credentials(rig)


def test_transport_and_payload_fail_closed(pilot):
    rig, client, headers = pilot
    payload = batch(rig, event(rig))
    for bad_headers in (
        {},
        {"Authorization": "Bearer owner-a"},
        {"Authorization": "Bearer " + "eazy_dt1." + rig.device["id"] + "." + "Z" * 43},
    ):
        assert client.post(URL, json=payload, headers=bad_headers).status_code == 401
    assert client.post("http://testserver" + URL, json=payload, headers=headers).status_code == 403
    for header in ("Forwarded", "X-Forwarded-For", "X-Forwarded-Proto"):
        assert (
            client.post(URL, json=payload, headers={**headers, header: "127.0.0.1"}).status_code
            == 403
        )
    with TestClient(
        client.app, base_url="https://testserver", client=("192.168.1.19", 5)
    ) as denied:
        assert denied.post(URL, json=payload, headers=headers).status_code == 403
    assert client.get("/api/v1/me", headers=headers).status_code == 404
    assert client.get("/docs").status_code == 404
    for value in ("0.0.0.0", "8.8.8.8", "169.254.1.2", "100.64.1.1", "localhost", "::1"):
        with pytest.raises(ValueError):
            pilot_address(value)
    with pytest.raises(ValueError):
        create_app(config(), device_peers=frozenset())
    disabled = config().model_copy(update={"device_telemetry_enabled": False})
    with pytest.raises(ValueError):
        create_app(disabled, device_peers=frozenset({PEER}))
    assert client.post(URL, content="x", headers=headers).status_code == 415
    json_headers = {**headers, "Content-Type": "application/json"}
    assert (
        client.post(
            URL, content=iter((b" " * MAX_BODY_BYTES, b" ")), headers=json_headers
        ).status_code
        == 413
    )
    assert (
        client.post(
            URL, content=b'{"schema_version":1,"schema_version":1}', headers=json_headers
        ).status_code
        == 422
    )

    row = event(rig)
    no_data = event(rig, 1, "NO_DATA")
    cases = [
        batch(rig, {**row, "sequence": True}),
        batch(rig, {**row, "measured_at": "1792900800"}),
        batch(rig, {**row, "measured_at": "2026-10-25T04:00:00Z"}),
        batch(rig, {**row, "measured_at": "2026-10-25T12:00+08:00"}),
        batch(rig, {**row, "measured_at": "2026-02-30T12:00:00+08:00"}),
        batch(rig, {**row, "measured_at": None}),
        batch(rig, {**row, "clock_status": "RTC_UNTRUSTED"}),
        batch(rig, {**row, "measurements": None}),
        batch(rig, {**no_data, "measurements": row["measurements"]}),
        batch(rig, {**row, "provenance": "PZEM_PILOT"}),
        batch(rig, row, device_id=rig.device["id"]),
        batch(rig, row, schema_version=True),
        batch(rig, row, row),
        batch(rig, no_data, row),
        batch(rig, *[event(rig, i) for i in range(61)]),
    ]
    for field, value in (
        ("frequency_hz", "44.9"),
        ("power_factor", "1.01"),
        ("voltage_v", 247.0),
        ("voltage_v", "79.9"),
        ("voltage_v", "260.1"),
        ("current_a", "100.001"),
        ("power_w", "23000.1"),
        ("current_a", "NaN"),
        ("cumulative_kwh", "1e3"),
    ):
        cases.append(batch(rig, {**row, "measurements": {**row["measurements"], field: value}}))
    for invalid in cases:
        response = client.post(URL, json=invalid, headers=headers)
        assert (
            response.status_code == 422
            and response.json()["error"]["code"] == "INVALID_DEVICE_BATCH"
        )
    assert not rig.records("deviceTelemetryReceipts")


def test_time_sequence_and_status_replay(pilot):
    rig, client, headers = pilot

    def upload(*events):
        response = client.post(URL, json=batch(rig, *events), headers=headers)
        assert response.status_code == 200, response.text
        return response.json()["acks"]

    rows = [
        event(rig, 40, "WARMUP", seconds=-5),
        event(rig, 41, seconds=1000),
        event(rig, 42, seconds=0),
        event(rig, 43, "NO_DATA", seconds=5),
        event(rig, 44, seconds=4),
        event(rig, 45, "INVALID", clock_ok=False),
        event(rig, 46, seconds=10),
        event(rig, 47, seconds=15, energy="0.120"),
        event(rig, 48, "NO_DATA", seconds=20),
        event(rig, 49, seconds=25),
    ]
    acks = upload(*rows)
    assert [ack["quality"] for ack in acks] == [
        "REJECTED",
        "REJECTED",
        "ACCEPTED",
        "STATUS_RECORDED",
        "REJECTED",
        "CLOCK_UNTRUSTED",
        "ACCEPTED",
        "QUARANTINED",
        "STATUS_RECORDED",
        "QUARANTINED",
    ]
    assert {ack["reason"] for ack in acks if ack["reason"]} == {
        "BEFORE_BINDING",
        "FUTURE_TIMESTAMP",
        "OUT_OF_ORDER_TIMESTAMP",
        "COUNTER_DECREASE",
        "EPOCH_QUARANTINED",
    }
    assert acks[6]["delta_kwh"] == "0.000"
    assert upload(event(rig, 30))[0]["reason"] == "OUT_OF_ORDER_SEQUENCE"
    assert upload(rows[4])[0] == acks[4]
    assert upload(rows[3])[0]["original_quality"] == "STATUS_RECORDED"
    assert upload({**rows[3], "sensor_status": "INVALID"})[0]["reason"] == "CONFLICTING_REPLAY"
    assert len(rig.records("energyCheckpoints")) == 2
    saved = rig.records("acceptedReadings")
    assert "GAP" in next(row for row in saved if row["sequence"] == 46)["flags"]
    rig.at += timedelta(days=91)
    assert upload(rows[2])[0]["quality"] == "DUPLICATE"
    assert upload(event(rig, 50))[0]["reason"] == "TOO_OLD"
    live = rig.telemetry.live(rig.owner, rig.point["id"])
    assert live["latest_event"]["sensor_status"] == "NO_DATA"
    assert live["latest"]["sequence"] == 46 and live["quality"] == "QUARANTINED"


def test_rotation_binding_revocation_and_rate_limit(pilot):
    rig, client, old = pilot
    other = Rig(rig.repo, rig.projection, uid="owner-b", at=rig.initial)
    assert client.post(URL, json=batch(other, event(other)), headers=old).status_code == 409
    assert (
        client.post(
            URL, json=batch(rig, event(rig), energy_epoch=binding(other)), headers=old
        ).status_code
        == 409
    )
    with pytest.raises(AppError, match="Owner permission"):
        issue(
            rig.management,
            Principal("tenant", Role.TENANT),
            rig.device["id"],
            binding(rig),
            binding(rig),
        )
    with pytest.raises(AppError) as wrong_owner:
        revoke(rig.management, other.owner, rig.device["id"])
    assert wrong_owner.value.status == 404
    headers = credentials(rig)
    payload = batch(rig, event(rig))
    assert client.post(URL, json=payload, headers=old).status_code == 401
    for _ in range(24):
        assert client.post(URL, json=payload, headers=headers).status_code == 200
    limited = client.post(URL, json=payload, headers=headers)
    assert limited.status_code == 429 and limited.headers["Retry-After"] == "60"
    rig.at += timedelta(minutes=1)
    assert (
        client.post(URL, json=payload, headers=headers).json()["acks"][0]["quality"] == "DUPLICATE"
    )
    rig.point = rig.management.bind_device(rig.owner, rig.point["id"], None, rig.point["version"])
    assert client.post(URL, json=payload, headers=headers).status_code == 409
    assert revoke(rig.management, rig.owner, rig.device["id"])
    assert not revoke(rig.management, rig.owner, rig.device["id"])
    assert rig.records(CREDENTIALS)[0]["verifier"] is None
    assert client.post(URL, json=payload, headers=headers).status_code == 401


def test_pilot_does_not_reuse_binding_after_epoch_change(pilot):
    rig, client, headers = pilot
    bid = binding(rig)
    new_epoch = "e" * 32

    def change_epoch(tx):
        old = tx.get("deviceBindings", bid)
        tx.put("deviceBindings", bid, {**old, "energy_epoch": new_epoch})

    rig.repo.run(change_epoch)
    with pytest.raises(AppError) as changed:
        issue(rig.management, rig.owner, rig.device["id"], bid, new_epoch)
    assert changed.value.code == "INVALID_ACTIVE_BINDING"
    assert client.post(URL, json=batch(rig, event(rig)), headers=headers).status_code == 409
    assert not rig.records("deviceTelemetryReceipts")


@pytest.mark.parametrize("change", ["revoke", "unbind"])
def test_authorization_is_rechecked_after_partial_batch(pilot, monkeypatch, change):
    rig, client, headers = pilot
    payload = batch(rig, event(rig, 0), event(rig, 1))
    original = DeviceTelemetryService.ingest_event

    def change_after_commit(self, credential, batch, event, now):
        ack = original(self, credential, batch, event, now)
        if event.sequence == 0:
            if change == "revoke":
                revoke(rig.management, rig.owner, rig.device["id"])
            else:
                rig.management.bind_device(rig.owner, rig.point["id"], None, rig.point["version"])
        return ack

    monkeypatch.setattr(DeviceTelemetryService, "ingest_event", change_after_commit)
    response = client.post(URL, json=payload, headers=headers)
    assert response.status_code == (401 if change == "revoke" else 409)
    assert [row["sequence"] for row in rig.records("acceptedReadings")] == [0]
    assert len(rig.records("deviceTelemetryReceipts")) == 1
    assert client.post(URL, json=payload, headers=headers).status_code == response.status_code


@pytest.mark.parametrize("boundary", ["exact", "straddle"])
def test_aggregate_boundaries_and_simulator_pricing_isolation(boundary):
    rig = Rig(
        MemoryRepository(), MemoryProjection(), at=datetime(2026, 10, 31, 15, 59, 45, tzinfo=UTC)
    )
    rig.accept(rig.row())
    rig.accept(rig.row(1, "100.001", seconds=5))
    pricing = PricingService(rig.repo, clock=lambda: rig.initial)
    before = pricing.preview(rig.owner, rig.point["id"], "2026-10")
    with pytest.raises(AppError) as mixed:
        credentials(rig)
    assert mixed.value.code == "PILOT_REQUIRES_NEW_BINDING"
    pilot_device = rig.management.provision_local_device(rig.owner, "PZEM fixture", "a" * 32)
    rig.point = rig.management.bind_device(
        rig.owner, rig.point["id"], pilot_device["id"], rig.point["version"]
    )
    rig.device = pilot_device
    rig.at += timedelta(minutes=2)
    app = create_app(
        config(),
        management_repository=rig.repo,
        telemetry_projection=rig.projection,
        device_peers=frozenset({PEER}),
    )
    with TestClient(app, base_url="https://testserver", client=(str(PEER), 1234)) as client:
        headers = credentials(rig)
        assert rig.accept(rig.row(9))["reason"] == "INVALID_ACTIVE_BINDING"
        rows = [
            event(rig, 1),
            event(rig, 2, energy="0.124"),
            event(rig, 3, energy="0.125", seconds=15 if boundary == "exact" else 16),
            event(rig, 4, energy="0.126"),
            event(rig, 5, energy="0.120"),
        ]
        response = client.post(URL, json=batch(rig, *rows), headers=headers)
        assert response.status_code == 200
    checkpoints = {
        row["sequence"]: row
        for row in rig.records("energyCheckpoints")
        if row["provenance"] == "PZEM_PILOT"
    }
    assert checkpoints[3]["allocations"]["month"]["status"] == (
        "ALLOCATED" if boundary == "exact" else "UNALLOCATED"
    )
    assert checkpoints[4]["allocations"]["month"]["status"] == "ALLOCATED"
    if boundary == "exact":
        assert checkpoints[3]["measured_at"] == "2026-10-31T16:00:00+00:00"
    assert pricing.preview(rig.owner, rig.point["id"], "2026-10") == before
    assert len(rig.records("pilotEnergyEpochs")) == len(rig.records("energyEpochs")) == 1
    assert not rig.records("wallets") and not rig.records("ledgerTransactions")
