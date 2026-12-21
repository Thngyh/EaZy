from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from backend.tests.test_firestore_retry import Client, repository
from fastapi.testclient import TestClient
from google.api_core.exceptions import Aborted
from management_support import FixtureIdentity, MemoryRepository
from pydantic import ValidationError
from simulator.scenarios import SCENARIOS, fixtures
from telemetry_support import MemoryProjection, Rig

from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.main import create_app
from eazy.telemetry.aggregation import bounds
from eazy.telemetry.models import Observation
from eazy.telemetry.service import TelemetryService


@pytest.fixture
def rig():
    return Rig(MemoryRepository(), MemoryProjection())


def test_baseline_decimal_deltas_and_replay_survive_detail_expiration(rig):
    first = rig.row(0, "123456789.123456789")
    assert rig.accept(first)["delta_kwh"] is None
    last = rig.row(1, "123456789.123456790")
    assert rig.accept(last)["delta_kwh"] == "1E-9"
    original = rig.records("usageAggregates")
    # Emulate eventual detail expiry; long-term checkpoints remain replay guards.
    rig.repo.records = {
        key: row for key, row in rig.repo.records.items() if key[0] != "acceptedReadings"
    }
    assert rig.accept(last)["quality"] == "DUPLICATE"
    assert rig.records("usageAggregates") == original
    assert len(rig.records("energyCheckpoints")) == 2
    assert all(Decimal(row["observed_kwh"]) >= 0 for row in original)
    assert all(row["observed_kwh"] == "1E-9" for row in original)


@pytest.mark.parametrize("abort_count", [4, 5])
def test_local_acceptance_paces_commit_retries_without_duplicate_usage(
    rig, monkeypatch, abort_count
):
    rig.accept(rig.row())
    row = rig.row(1, "100.001")
    client = Client(rig.repo.records)
    client.commit_errors.extend(Aborted("Injected acceptance conflict") for _ in range(abort_count))
    pauses = []
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)
    service = TelemetryService(
        repository(monkeypatch, client), rig.projection, clock=lambda: row.measured_at
    )

    if abort_count == 5:
        with pytest.raises(AppError) as failed:
            service.ingest_local(rig.owner, row)
        assert failed.value.status == 503 and failed.value.retryable
        assert client.records == rig.repo.records
        assert client.commits == 5 and client.budgets == [5]
        assert rig.projection.read(rig.point["id"], row.binding_id)["sequence"] == 0
    else:
        result = service.ingest_local(rig.owner, row)
        assert result["quality"] == "ACCEPTED" and result["delta_kwh"] == "0.001"
        assert service.ingest_local(rig.owner, row)["quality"] == "DUPLICATE"
        assert len([key for key in client.records if key[0] == "acceptedReadings"]) == 2
        assert len([key for key in client.records if key[0] == "energyCheckpoints"]) == 2
        aggregates = [
            record for key, record in client.records.items() if key[0] == "usageAggregates"
        ]
        assert aggregates and {record["observed_kwh"] for record in aggregates} == {"0.001"}
        assert rig.projection.read(rig.point["id"], row.binding_id)["sequence"] == 1
    assert len(pauses) == 4 and sum(pauses) <= 0.75


@pytest.mark.parametrize(
    "field,value",
    [
        ("voltage_v", "NaN"),
        ("current_a", "Infinity"),
        ("cumulative_kwh", "-1"),
        ("power_w", "60001"),
        ("voltage_v", "301"),
        ("current_a", "201"),
        ("cumulative_kwh", 1.25),
        ("voltage_v", True),
        ("sequence", True),
        ("sequence", -1),
        ("units", "mV,A,W,Wh"),
        ("power_w", None),
        ("voltage_v", "1e2"),
        ("cumulative_kwh", "0.0000000001"),
        ("measured_at", "2026-10-25T04:00:00"),
        ("measured_at", 123456),
        ("connectivity", "OFFLINE"),
        ("actual_supply", "OFF"),
    ],
)
def test_invalid_formats_units_and_finite_precision(rig, field, value):
    data = rig.row().model_dump(mode="json")
    with pytest.raises(ValidationError):
        Observation.model_validate({**data, field: value})
    assert rig.records("acceptedReadings") == []


def test_duplicate_conflict_out_of_order_and_reset_latches_epoch(rig):
    first = rig.row(0)
    assert rig.accept(first)["quality"] == "ACCEPTED"
    assert rig.accept(rig.row(0, "101"))["reason"] == "CONFLICTING_REPLAY"
    assert rig.accept(rig.row(2, "100.02"))["quality"] == "ACCEPTED"
    assert rig.accept(rig.row(1, "100.01"))["reason"] == "OUT_OF_ORDER_SEQUENCE"
    assert rig.accept(rig.row(3, "0"))["reason"] == "COUNTER_DECREASE"
    assert rig.accept(rig.row(4, "101"))["reason"] == "EPOCH_QUARANTINED"
    assert len(rig.records("energyCheckpoints")) == 2
    assert rig.telemetry.live(rig.owner, rig.point["id"])["quality"] == "QUARANTINED"
    usage = rig.telemetry.usage(
        rig.owner, rig.point["id"], "hour", rig.initial, rig.at + timedelta(hours=1), 50, None
    )
    assert usage["has_quarantined_epochs"] is True


def test_binding_owner_epoch_unassignment_and_replacement(rig):
    old = rig.row()
    rig.accept(old)
    wrong = rig.management.provision_local_device(
        Principal("owner-b", Role.OWNER), "Other owner", uuid4().hex
    )
    assert rig.accept(rig.row(device_id=wrong["id"]))["reason"] == "INVALID_ACTIVE_BINDING"
    assert rig.accept(rig.row(energy_epoch=uuid4().hex))["reason"] == "INVALID_ACTIVE_BINDING"
    with pytest.raises(AppError):
        rig.telemetry.ingest_local(Principal("owner-b", Role.OWNER), old)
    rig.point = rig.management.bind_device(rig.owner, rig.point["id"], None, rig.point["version"])
    assert rig.accept(old)["reason"] == "INVALID_ACTIVE_BINDING"
    assert rig.telemetry.live(rig.owner, rig.point["id"])["latest"] is None
    device = rig.management.provision_local_device(rig.owner, "Replacement", uuid4().hex)
    rig.point = rig.management.bind_device(
        rig.owner, rig.point["id"], device["id"], rig.point["version"]
    )
    rig.device = device
    assert rig.accept(rig.row(0, "900"))["delta_kwh"] is None
    assert rig.accept(rig.row(1, "900.001"))["delta_kwh"] == "0.001"
    assert len(rig.records("energyCheckpoints")) == 3
    assert rig.accept(old)["reason"] == "INVALID_ACTIVE_BINDING"
    assert all(r["monitoring_point_id"] == rig.point["id"] for r in rig.records("usageAggregates"))


def test_timestamps_zero_load_staleness_and_gaps(rig):
    future = rig.row(1)
    assert rig.telemetry.ingest_local(rig.owner, future)["reason"] == "FUTURE_TIMESTAMP"
    assert rig.accept(rig.row(seconds=-1))["reason"] == "BEFORE_BINDING"
    assert rig.accept(rig.row(power_w="400"))["reason"] == "CONFLICTING_ELECTRICAL_VALUES"
    assert rig.accept(rig.row(power_w="0", current_a="0"))["quality"] == "ACCEPTED"
    rig.at += timedelta(minutes=10)
    live = rig.telemetry.live(rig.owner, rig.point["id"])
    assert live["freshness"] == "STALE" and live["latest"]["power_w"] == "0"
    stale = rig.row(1, "100.1", seconds=200)
    rig.accept(stale)
    assert {"STALE", "GAP"} <= set(rig.records("energyCheckpoints")[-1]["flags"]) or any(
        {"STALE", "GAP"} <= set(r["flags"]) for r in rig.records("energyCheckpoints")
    )
    assert rig.accept(rig.row(2, "100.2", seconds=199))["reason"] == "OUT_OF_ORDER_TIMESTAMP"
    assert all(a["has_gaps"] for a in rig.records("usageAggregates"))
    rig.at += timedelta(days=91)
    assert (
        rig.telemetry.ingest_local(rig.owner, rig.row(2, "100.2", seconds=201))["reason"]
        == "TOO_OLD"
    )


@pytest.mark.parametrize(
    "at,crossed",
    [
        (datetime(2026, 10, 25, 4, 59, 55, tzinfo=UTC), {"hour"}),
        (datetime(2026, 10, 25, 15, 59, 55, tzinfo=UTC), {"hour", "day"}),
        (datetime(2026, 10, 31, 15, 59, 55, tzinfo=UTC), {"hour", "day", "month"}),
    ],
)
def test_calendar_boundary_delta_never_prorated(at, crossed):
    rig = Rig(MemoryRepository(), MemoryProjection(), at=at)
    rig.accept(rig.row())
    rig.accept(rig.row(1, "100.01"))
    for interval in ("hour", "day", "month"):
        values = [r for r in rig.records("usageAggregates") if r["interval"] == interval]
        assert sum(Decimal(r["observed_kwh"]) for r in values) == (
            Decimal(0) if interval in crossed else Decimal("0.01")
        )
        assert any(r["has_unallocated"] for r in values) == (interval in crossed)
        assert all(r["quality"] == "PARTIAL" and not r["complete"] for r in values)
    evidence = [r for r in rig.records("energyCheckpoints") if r["delta_kwh"] is not None][0]
    assert evidence["delta_kwh"] == "0.01"
    assert bounds(at, "day")[0].hour == 16


def test_exact_boundary_is_contained_and_missing_bins_are_unknown():
    at = datetime(2026, 10, 31, 15, 59, 50, tzinfo=UTC)
    rig = Rig(MemoryRepository(), MemoryProjection(), at=at)
    rig.accept(rig.row())
    rig.accept(rig.row(1, "100.01"))
    assert all(r["observed_kwh"] == "0.01" for r in rig.records("usageAggregates"))
    rig.at += timedelta(days=2)
    assert all(not r["complete"] for r in rig.records("usageAggregates"))
    # No invented rows/zero consumption for periods with no observation.
    result = rig.telemetry.usage(
        rig.owner, rig.point["id"], "hour", at + timedelta(days=1), at + timedelta(days=2), 2, None
    )
    assert result["items"] == [] and result["next_cursor"]


def test_concurrent_replay_restart_and_rtdb_failure_recovery(rig):
    rig.projection.fail = True
    row = rig.row()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: rig.accept(row), range(4)))
    assert sorted(r["quality"] for r in results) == [
        "ACCEPTED",
        "DUPLICATE",
        "DUPLICATE",
        "DUPLICATE",
    ]
    assert all(r["projection_status"] == "PENDING" for r in results)
    assert len(rig.records("energyCheckpoints")) == 1
    restarted = TelemetryService(rig.repo, rig.projection, clock=lambda: rig.at)
    assert restarted.live(rig.owner, rig.point["id"])["projection_status"] == "UNAVAILABLE"
    rig.projection.fail = False
    assert restarted.recover()["items"][0]["status"] == "SYNCED"
    assert restarted.recover()["items"] == []
    first = rig.records("acceptedReadings")[0]
    rig.accept(rig.row(1, "100.001"))
    rig.projection.advance(first)
    assert restarted.live(rig.owner, rig.point["id"])["latest"]["sequence"] == 1
    assert rig.projection.read(rig.point["id"], rig.point["active_binding_id"])["sequence"] == 1


def test_obsolete_pending_intent_cannot_project_into_replacement(rig):
    rig.projection.fail = True
    rig.accept(rig.row())
    rig.management.bind_device(rig.owner, rig.point["id"], None, rig.point["version"])
    rig.projection.fail = False
    rig.telemetry.recover()
    assert rig.projection.values == {}
    assert rig.records("telemetryProjections")[0]["status"] == "OBSOLETE"


def test_scoped_apis_pending_rejected_same_token_revocation_and_forged_posts(rig):
    identity = FixtureIdentity()
    rig.accept(rig.row())
    invite = rig.management.create_invite(rig.owner, rig.property["id"], 24)
    tenant = Principal("tenant-a", Role.TENANT)
    request = rig.management.submit_join(tenant, invite["code"])
    settings = Settings(_env_file=None, EAZY_ENV="test")
    with TestClient(
        create_app(
            settings,
            verifier=identity,
            identities=identity,
            management_repository=rig.repo,
            telemetry_projection=rig.projection,
        )
    ) as client:
        urls = [
            f"/api/v1/monitoring-points/{rig.point['id']}/{suffix}" for suffix in ("live", "usage")
        ]
        headers = {"Authorization": "Bearer tenant-a"}
        for url in urls:
            assert client.get(url, headers=headers).status_code == 404
            assert client.get(url, headers={"Authorization": "Bearer owner-b"}).status_code == 404
        lease = rig.management.decide_join(rig.owner, request["id"], True, [], [rig.point["id"]])
        for url in urls:
            assert client.get(url, headers=headers).status_code == 200
        rig.management.end_tenancy(rig.owner, lease["id"], 1, "Test revocation")
        for url in urls:
            assert client.get(url, headers=headers).status_code == 404
        for actor in ("owner-a", "tenant-a"):
            for path in (
                "/api/v1/device/telemetry",
                "/device/telemetry",
                "/api/v1/internal/simulator/telemetry",
            ):
                assert (
                    client.post(
                        path,
                        headers={"Authorization": "Bearer " + actor},
                        json=rig.row().model_dump(mode="json"),
                    ).status_code
                    == 404
                )
        usage = client.get(urls[1], headers={"Authorization": "Bearer owner-a"}).json()
        assert usage["safely_additive"] is False and usage["empty_intervals"] == "UNKNOWN_NOT_ZERO"
        assert (
            client.get(
                urls[1] + "?interval=year", headers={"Authorization": "Bearer owner-a"}
            ).status_code
            == 422
        )


def test_simulator_all_scenarios_are_deterministic(rig):
    for scenario in SCENARIOS:
        args = dict(
            device_id=rig.device["id"],
            point_id=rig.point["id"],
            binding_id=rig.point["active_binding_id"],
            start=rig.initial,
            replacement_device_id="a" * 32,
            replacement_binding_id="b" * 32,
        )
        assert fixtures(scenario, **args) == fixtures(scenario, **args)
    rows = fixtures(
        "zero",
        device_id=rig.device["id"],
        point_id=rig.point["id"],
        binding_id=rig.point["active_binding_id"],
        start=rig.initial,
    )
    for row in rows:
        rig.accept(Observation.model_validate(row))
    assert all(r["observed_kwh"] == "0E-9" for r in rig.records("usageAggregates"))


def test_concurrent_different_sequences_preserve_total_and_newest_live(rig):
    rig.accept(rig.row())
    rows = [rig.row(1, "100.01"), rig.row(2, "100.02")]
    rig.at = rows[-1].measured_at
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda row: rig.telemetry.ingest_local(rig.owner, row), rows))
    assert rig.telemetry.live(rig.owner, rig.point["id"])["latest"]["sequence"] == 2
    assert all(row["observed_kwh"] == "0.02" for row in rig.records("usageAggregates"))


def test_usage_bounded_pagination_and_invalid_range_inputs(rig):
    rig.accept(rig.row())
    end = rig.initial + timedelta(days=3)
    page = rig.telemetry.usage(rig.owner, rig.point["id"], "hour", rig.initial, end, 2, None)
    second = rig.telemetry.usage(
        rig.owner,
        rig.point["id"],
        "hour",
        rig.initial,
        end,
        2,
        datetime.fromisoformat(page["next_cursor"]),
    )
    assert second["next_cursor"] != page["next_cursor"]
    for start, until, cursor in (
        (rig.initial, rig.initial, None),
        (rig.initial.replace(tzinfo=None), end, None),
        (datetime.max.replace(tzinfo=UTC), end, None),
        (rig.initial, end, rig.initial - timedelta(hours=1)),
        (rig.initial, end, rig.initial + timedelta(seconds=1)),
    ):
        with pytest.raises(AppError):
            rig.telemetry.usage(rig.owner, rig.point["id"], "hour", start, until, 2, cursor)


def test_projection_acknowledgement_failure_keeps_durable_acceptance_pending():
    class FaultRepository(MemoryRepository):
        fail_next = False

        def run(self, operation):
            if self.fail_next:
                self.fail_next = False
                raise AppError(
                    "DATABASE_UNAVAILABLE", "Synthetic acknowledgement failure", 503, True
                )
            return super().run(operation)

    repository = FaultRepository()

    class AckFailureProjection(MemoryProjection):
        first = True

        def advance(self, reading):
            super().advance(reading)
            if self.first:
                self.first = False
                repository.fail_next = True

    rig = Rig(repository, AckFailureProjection())
    result = rig.accept(rig.row())
    assert result["quality"] == "ACCEPTED" and result["projection_status"] == "PENDING"
    assert rig.records("telemetryProjections")[0]["status"] == "PENDING"
    assert rig.telemetry.recover()["items"][0]["status"] == "SYNCED"
    assert len(rig.records("energyCheckpoints")) == 1
    assert all(row["revision"] == 1 for row in rig.records("usageAggregates"))
