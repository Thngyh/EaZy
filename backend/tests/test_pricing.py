"""Stage 5A non-posting Custom pricing contract and financial isolation."""

from copy import deepcopy
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from management_support import FixtureIdentity, MemoryRepository

from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.main import create_app
from eazy.management.service import ManagementService
from eazy.pricing.service import PricingService, checked_rate, month_at
from eazy.telemetry.aggregation import aggregate_key, bounds


@pytest.fixture
def setup():
    repo = MemoryRepository()
    owner = Principal("owner-a", Role.OWNER)
    tenant = Principal("tenant-a", Role.TENANT)
    mgmt = ManagementService(repo)
    prop = mgmt.create_property(owner, {"name": "A", "address": "", "description": ""})
    point = mgmt.create_child(
        owner,
        prop["id"],
        "monitoring_point",
        {"name": "Kitchen", "description": "", "unit_id": None, "prepaid_enabled": False},
    )
    invite = mgmt.create_invite(owner, prop["id"], 24)
    request = mgmt.submit_join(tenant, invite["code"])
    mgmt.decide_join(owner, request["id"], True, [], [point["id"]])
    now = datetime(2026, 10, 28, 4, 0, tzinfo=UTC)
    service = PricingService(repo, lambda: now)
    return repo, service, point, owner, tenant, now


def financial(repo):
    collections = {
        "wallets",
        "walletOperations",
        "ledgerTransactions",
        "walletTransactions",
        "financialDecisions",
        "financialAuditEvents",
    }
    return deepcopy({k: v for k, v in repo.records.items() if k[0] in collections})


def month_aggregate(repo, point, month="2026-11", observed="5.75", **changes):
    start, end, _ = bounds(
        datetime(int(month[:4]), int(month[5:]), 1, tzinfo=ZoneInfo("Asia/Kuala_Lumpur")),
        "month",
    )
    key = aggregate_key(point["id"], "month", start)
    value = {
        "id": key,
        "monitoring_point_id": point["id"],
        "observed_kwh": observed,
        "delta_count": 1,
        "baseline_count": 1,
        "quality": "PARTIAL",
        "complete": False,
        "has_unallocated": False,
        "has_gaps": False,
        "revision": 2,
        "interval_start": start.isoformat(),
        "interval_end": end.isoformat(),
    }
    value.update(changes)
    repo.run(lambda tx: tx.put("usageAggregates", key, value))
    return key


def test_decimal_rate_precision_and_future_month(setup):
    repo, s, point, owner, tenant, now = setup
    with pytest.raises(AppError, match="INVALID_EFFECTIVE_MONTH"):
        s.configure(
            owner,
            point["id"],
            {
                "mode": "CUSTOM_FIXED_RATE",
                "rate_rm_per_kwh": "0.5",
                "effective_month": "2026-10",
                "expected_version": 0,
            },
        )
    for invalid in ["-1", "0", "1e2", "1.0000001", "101", "NaN"]:
        with pytest.raises(AppError, match="INVALID_RATE"):
            checked_rate(invalid)
    assert month_at(now) == "2026-10"
    assert checked_rate("0.500000") == "0.500000"
    assert not financial(repo)


def test_preview_versions_supersession_and_amount(setup):
    repo, s, point, owner, tenant, now = setup
    before = financial(repo)
    future = {
        "mode": "CUSTOM_FIXED_RATE",
        "rate_rm_per_kwh": "0.50",
        "effective_month": "2026-11",
        "expected_version": 0,
    }
    first = s.configure(owner, point["id"], future)
    assert first["version"] == 1
    assert s.detail(tenant, point["id"])["active"] is None
    assert s.detail(tenant, point["id"])["scheduled"]["id"] == first["id"]
    assert s.preview(tenant, point["id"], "2026-10")["unrounded_cost_rm"] is None
    key = month_aggregate(repo, point)
    result = s.preview(tenant, point["id"], "2026-11")
    assert result["calculation_availability"] == "AVAILABLE"
    assert result["unrounded_cost_rm"] == "2.875"
    assert result["rounded_preview_sen"] == 288
    assert result["usage_completeness"] == "PARTIAL"
    assert result["aggregate_id"] == key
    assert result["aggregate_revision"] == 2
    assert result["non_posting"]
    assert financial(repo) == before
    second = s.configure(
        owner,
        point["id"],
        {
            **future,
            "rate_rm_per_kwh": "0.60",
            "expected_version": 1,
        },
    )
    assert second["supersedes_id"] == first["id"]
    assert s.detail(owner, point["id"])["version"] == 2
    assert len(s.detail(owner, point["id"])["history"]) == 2
    assert s.preview(tenant, point["id"], "2026-11")["rounded_preview_sen"] == 345
    with pytest.raises(AppError, match="STALE_VERSION"):
        s.configure(owner, point["id"], {**future, "expected_version": 1})
    assert financial(repo) == before


def test_unavailable_and_zero_observed_evidence(setup):
    repo, s, point, owner, tenant, now = setup
    s.configure(
        owner,
        point["id"],
        {
            "mode": "CUSTOM_FIXED_RATE",
            "rate_rm_per_kwh": "1.00",
            "effective_month": "2026-11",
            "expected_version": 0,
        },
    )
    assert s.preview(owner, point["id"], "2026-11")["rounded_preview_sen"] is None
    month_aggregate(repo, point, observed="0", delta_count=0)
    assert (
        s.preview(owner, point["id"], "2026-11")["calculation_availability"] == "NO_MEASURED_DELTA"
    )
    month_aggregate(repo, point, observed="0", delta_count=1)
    zero = s.preview(owner, point["id"], "2026-11")
    assert zero["rounded_preview_sen"] == 0
    month_aggregate(repo, point, has_gaps=True)
    assert s.preview(owner, point["id"], "2026-11")["rounded_preview_sen"] is None
    month_aggregate(repo, point, has_unallocated=True, observed="2")
    partial = s.preview(owner, point["id"], "2026-11")
    assert partial["rounded_preview_sen"] == 200
    assert "UNALLOCATED_ENERGY_EXCLUDED" in partial["warnings"]
    before = financial(repo)
    for _ in range(3):
        s.preview(owner, point["id"], "2026-11")
    assert financial(repo) == before


def test_verified_tnb_preview_and_denied_scopes_cannot_post(setup):
    repo, s, point, owner, tenant, now = setup
    s.configure(
        owner,
        point["id"],
        {
            "mode": "TNB_DOMESTIC_GENERAL",
            "effective_month": "2026-11",
            "rate_rm_per_kwh": None,
            "expected_version": 0,
        },
    )
    month_aggregate(repo, point)
    result = s.preview(tenant, point["id"], "2026-11")
    assert result["calculation_availability"] == "AVAILABLE"
    assert result["rounded_preview_sen"] == 112
    assert sum(result["components"].values()) == 112
    assert result["non_posting"]
    month_aggregate(repo, point, month="2028-01")
    assert s.preview(tenant, point["id"], "2028-01")["calculation_availability"] == "TNB_UNVERIFIED"
    before = financial(repo)
    with pytest.raises(AppError):
        s.configure(
            tenant,
            point["id"],
            {
                "mode": "CUSTOM_FIXED_RATE",
                "effective_month": "2026-12",
                "rate_rm_per_kwh": "1",
                "expected_version": 1,
            },
        )
    with pytest.raises(AppError):
        s.preview(Principal("owner-b", Role.OWNER), point["id"], "2026-11")
    with pytest.raises(AppError):
        s.preview(owner, "f" * 32, "2026-11")
    assert financial(repo) == before


def test_api_preview_no_wallet_creation(setup):
    repo, s, point, owner, tenant, now = setup
    identities = FixtureIdentity()
    with TestClient(
        create_app(
            Settings(_env_file=None, EAZY_ENV="test"),
            verifier=identities,
            identities=identities,
            management_repository=repo,
        )
    ) as client:
        path = f"/api/v1/monitoring-points/{point['id']}"
        before = financial(repo)
        assert (
            client.get(
                path + "/billing/preview", headers={"Authorization": "Bearer tenant-a"}
            ).status_code
            == 200
        )
        assert (
            client.get(
                path + "/billing/preview", headers={"Authorization": "Bearer owner-b"}
            ).status_code
            == 404
        )
        assert client.get(path + "/billing/preview").status_code == 401
        assert financial(repo) == before


def test_rate_history_across_months_and_pending_supersession(setup):
    repo, s, point, owner, tenant, now = setup
    before = financial(repo)
    s.clock = lambda: datetime(2026, 10, 28, 4, tzinfo=UTC)
    november = s.configure(
        owner,
        point["id"],
        {
            "mode": "CUSTOM_FIXED_RATE",
            "rate_rm_per_kwh": "0.50",
            "effective_month": "2026-11",
            "expected_version": 0,
        },
    )
    for month in ("2026-11", "2026-12", "2027-01"):
        month_aggregate(repo, point, month=month)
    s.clock = lambda: datetime(2026, 11, 15, 4, tzinfo=UTC)
    assert s.detail(owner, point["id"])["active"]["id"] == november["id"]
    december = s.configure(
        owner,
        point["id"],
        {
            "mode": "CUSTOM_FIXED_RATE",
            "rate_rm_per_kwh": "0.60",
            "effective_month": "2026-12",
            "expected_version": 1,
        },
    )
    assert s.preview(tenant, point["id"], "2026-11")["rounded_preview_sen"] == 288
    assert s.preview(tenant, point["id"], "2026-12")["rounded_preview_sen"] == 345
    january = s.configure(
        owner,
        point["id"],
        {
            "mode": "CUSTOM_FIXED_RATE",
            "rate_rm_per_kwh": "0.70",
            "effective_month": "2027-01",
            "expected_version": 2,
        },
    )
    assert january["supersedes_id"] == december["id"]
    active = s.detail(owner, point["id"])
    assert active["active"]["id"] == november["id"]
    assert active["scheduled"]["id"] == january["id"]
    assert len(active["history"]) == 3
    assert s.preview(tenant, point["id"], "2026-11")["rounded_preview_sen"] == 288
    assert s.preview(tenant, point["id"], "2026-12")["rounded_preview_sen"] == 288
    assert s.preview(tenant, point["id"], "2027-01")["rounded_preview_sen"] == 403
    s.clock = lambda: datetime(2027, 1, 10, 4, tzinfo=UTC)
    assert s.detail(owner, point["id"])["active"]["id"] == january["id"]
    assert s.detail(owner, point["id"])["scheduled"] is None
    assert s.preview(tenant, point["id"], "2026-11")["rate_version_id"] == november["id"]
    assert s.preview(tenant, point["id"], "2026-12")["rate_version_id"] == november["id"]
    assert financial(repo) == before


def test_pending_replacement_before_first_activation_does_not_backfill(setup):
    repo, s, point, owner, tenant, now = setup
    first = s.configure(
        owner,
        point["id"],
        {
            "mode": "CUSTOM_FIXED_RATE",
            "rate_rm_per_kwh": "0.50",
            "effective_month": "2026-11",
            "expected_version": 0,
        },
    )
    replacement = s.configure(
        owner,
        point["id"],
        {
            "mode": "CUSTOM_FIXED_RATE",
            "rate_rm_per_kwh": "0.70",
            "effective_month": "2026-12",
            "expected_version": 1,
        },
    )
    month_aggregate(repo, point, month="2026-11")
    month_aggregate(repo, point, month="2026-12")
    assert replacement["supersedes_id"] == first["id"]
    assert s.preview(tenant, point["id"], "2026-11")["calculation_availability"] == (
        "RATE_NOT_EFFECTIVE"
    )
    assert s.preview(tenant, point["id"], "2026-11")["unrounded_cost_rm"] is None
    assert s.preview(tenant, point["id"], "2026-12")["rounded_preview_sen"] == 403
    assert len(s.detail(owner, point["id"])["history"]) == 2


def test_malaysian_month_changes_at_utc_1600():
    assert month_at(datetime(2026, 12, 31, 15, 59, 59, tzinfo=UTC)) == "2026-12"
    assert month_at(datetime(2026, 12, 31, 16, 0, 0, tzinfo=UTC)) == "2027-01"


@pytest.mark.parametrize("has_active", [False, True])
@pytest.mark.parametrize("targets", [("2027-01", "2026-12", "2027-02"), ("2026-12",) * 3])
def test_repeated_pending_replacements_preserve_history_and_months(setup, has_active, targets):
    repo, s, point, owner, tenant, now = setup
    active = None
    if has_active:
        active = s.configure(
            owner,
            point["id"],
            {
                "mode": "CUSTOM_FIXED_RATE",
                "rate_rm_per_kwh": "0.50",
                "effective_month": "2026-11",
                "expected_version": 0,
            },
        )
    s.clock = lambda: datetime(2026, 11, 15, tzinfo=UTC)
    previous = None
    saved = {}
    for version, target in enumerate(targets, start=int(has_active)):
        revision = s.configure(
            owner,
            point["id"],
            {
                "mode": "CUSTOM_FIXED_RATE",
                "rate_rm_per_kwh": "0.70",
                "effective_month": target,
                "expected_version": version,
            },
        )
        assert revision["supersedes_id"] == (previous["id"] if previous else None)
        saved[revision["id"]] = deepcopy(revision)
        for key, value in saved.items():
            assert repo.records[("rateVersions", key)] == value
        previous = revision
    for month in ("2026-11", "2026-12", "2027-01", "2027-02"):
        month_aggregate(repo, point, month=month)
    # Existing financial evidence must also remain untouched by preview reads.
    for collection in (
        "wallets",
        "walletOperations",
        "ledgerTransactions",
        "walletTransactions",
        "financialDecisions",
        "financialAuditEvents",
    ):
        repo.run(lambda tx, c=collection: tx.create(c, "sentinel", {"id": "sentinel"}))
    before = deepcopy(repo.records)
    for _ in range(2):
        for month in ("2026-11", "2026-12", "2027-01", "2027-02"):
            chosen = previous if month >= targets[-1] else active
            result = s.preview(tenant, point["id"], month)
            assert result["rate_version_id"] == (chosen["id"] if chosen else None)
            assert result["rounded_preview_sen"] == (
                403 if chosen == previous else 288 if chosen else None
            )
            assert result["non_posting"] is True
    assert repo.records == before
    with pytest.raises(AppError, match="STALE_VERSION"):
        s.configure(
            owner,
            point["id"],
            {
                "mode": "CUSTOM_FIXED_RATE",
                "rate_rm_per_kwh": "1",
                "effective_month": "2027-03",
                "expected_version": 0,
            },
        )
    assert repo.records == before


def test_schedule_activates_at_malaysia_boundary_and_cannot_be_superseded(setup):
    repo, s, point, owner, tenant, now = setup
    s.clock = lambda: datetime(2026, 12, 31, 15, 59, 59, tzinfo=UTC)
    january = s.configure(
        owner,
        point["id"],
        {
            "mode": "CUSTOM_FIXED_RATE",
            "rate_rm_per_kwh": "0.50",
            "effective_month": "2027-01",
            "expected_version": 0,
        },
    )
    assert s.detail(owner, point["id"])["active"] is None
    assert s.detail(owner, point["id"])["scheduled"] == january
    s.clock = lambda: datetime(2026, 12, 31, 16, 0, 0, tzinfo=UTC)
    assert s.detail(owner, point["id"])["active"] == january
    assert s.detail(owner, point["id"])["scheduled"] is None
    before = deepcopy(repo.records)
    with pytest.raises(AppError, match="INVALID_EFFECTIVE_MONTH"):
        s.configure(
            owner,
            point["id"],
            {
                "mode": "CUSTOM_FIXED_RATE",
                "rate_rm_per_kwh": "0.60",
                "effective_month": "2027-01",
                "expected_version": 1,
            },
        )
    assert repo.records == before
    february = s.configure(
        owner,
        point["id"],
        {
            "mode": "CUSTOM_FIXED_RATE",
            "rate_rm_per_kwh": "0.60",
            "effective_month": "2027-02",
            "expected_version": 1,
        },
    )
    assert february["supersedes_id"] is None
    month_aggregate(repo, point, month="2027-01")
    assert s.preview(tenant, point["id"], "2027-01")["rate_version_id"] == january["id"]
    assert repo.records[("rateVersions", january["id"])] == january
