"""Current scope, incomplete history, per-binding provenance and no money effects."""

from copy import deepcopy
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

import pytest
from analysis_support import NOW, seed_history
from management_support import MemoryRepository
from telemetry_support import MemoryProjection, Rig

from eazy.analysis.service import AnalysisService
from eazy.domain import AppError, Principal, Role
from eazy.pricing.service import PricingService


@pytest.fixture
def history():
    repository = MemoryRepository()
    rig = Rig(repository, MemoryProjection(), at=NOW - timedelta(days=100))
    identifiers = seed_history(repository, rig.point)
    service = AnalysisService(repository, lambda: NOW)
    return rig, service, identifiers


def modify(rig, collection, key, **changes):
    def write(tx):
        value = tx.get(collection, key)
        tx.put(collection, key, {**value, **changes})

    rig.repo.run(write)


def test_read_only_advisory_has_source_audit_and_no_claim_to_complete_daily_usage(history):
    rig, service, _ = history
    before = deepcopy(rig.repo.records)
    result = service.analyze(rig.owner, rig.point["id"])
    assert result["status"] == "AVAILABLE_EXPERIMENTAL"
    assert result["advisory_only"] is True and result["non_posting"] is True
    assert result["dataset"]["consecutive_days_through_yesterday"] == 70
    assert result["dataset"]["reason_counts"] == {"MISSING": 20, "OBSERVED_PARTIAL": 70}
    assert result["dataset"]["coverage"] == "PARTIAL_UNVERIFIED_NOT_TOTAL_USAGE"
    assert result["dataset"]["imputation"] == "NONE"
    assert result["data_origin"] == "SIMULATED"
    assert result["forecast_date"] == "2026-12-01"
    assert result["estimated_cost"] is None
    assert rig.repo.records == before


def test_explicit_evaluation_persists_once_immutable_evidence_only(history):
    rig, service, _ = history
    before = deepcopy(rig.repo.records)
    first = service.analyze(rig.owner, rig.point["id"], persist=True)
    second = service.analyze(rig.owner, rig.point["id"], persist=True)
    assert first == second
    assert len(rig.records("analysisRuns")) == 1
    after = deepcopy(rig.repo.records)
    assert set(after) - set(before) == {("analysisRuns", first["id"])}
    for key in before:
        assert after[key] == before[key]
    found = service.history(rig.owner, rig.point["id"], 10, None)
    assert found["items"] == [first] and found["next_cursor"] is None
    assert first["prediction"]["selected_method"] in {
        "LAST_VALUE",
        "MOVING_MEAN_7",
        "SEASONAL_NAIVE_7",
        "RIDGE_REGRESSION",
    }


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"has_gaps": True}, "GAP_OR_UNALLOCATED"),
        ({"has_unallocated": True}, "GAP_OR_UNALLOCATED"),
        ({"delta_count": 0}, "BASELINE_ONLY"),
        ({"data_origin": "SYNTHETIC_TEST"}, "MIXED_ORIGIN"),
        ({"complete": True}, "UNKNOWN_QUALITY"),
        ({"quality": "VERIFIED"}, "UNKNOWN_QUALITY"),
        ({"delta_count": True}, "UNKNOWN_QUALITY"),
    ],
)
def test_a_bad_latest_day_does_not_become_zero_or_reuse_old_eligible_history(
    history, changes, reason
):
    rig, service, ids = history
    modify(rig, "usageAggregates", ids[-1][0], **changes)
    result = service.analyze(rig.owner, rig.point["id"])
    assert result["status"] == "INSUFFICIENT_HISTORY" and result["prediction"] is None
    assert result["dataset"]["series"][-1]["observed_kwh"] is None
    assert result["dataset"]["series"][-1]["reason"] == reason
    assert result["dataset"]["consecutive_days_through_yesterday"] == 0


@pytest.mark.parametrize(
    "changes",
    [
        {"binding_id": "a" * 32},
        {"quality": "QUARANTINED"},
        {"monitoring_point_id": "b" * 32},
        {"provenance": "PZEM_PILOT"},
    ],
)
def test_checkpoint_identity_quality_and_source_cannot_be_combined(history, changes):
    rig, service, ids = history
    modify(rig, "acceptedReadings", ids[-1][1], **changes)
    result = service.analyze(rig.owner, rig.point["id"])
    assert result["prediction"] is None


def test_quarantined_epoch_has_no_forecast_even_with_large_historical_dataset(history):
    rig, service, _ = history
    rig.repo.run(
        lambda tx: tx.put("energyEpochs", rig.point["active_binding_id"], {"blocked": True})
    )
    result = service.analyze(rig.owner, rig.point["id"])
    assert result["prediction"] is None
    assert result["dataset"]["reason_counts"]["QUARANTINED_EPOCH"] == 70


def test_malformed_numeric_data_fails_closed_without_persisting_anything(history):
    rig, service, ids = history
    modify(rig, "usageAggregates", ids[-1][0], observed_kwh="NaN")
    before = deepcopy(rig.repo.records)
    with pytest.raises(AppError) as error:
        service.analyze(rig.owner, rig.point["id"], persist=True)
    assert error.value.code == "INVALID_ANALYSIS_EVIDENCE" and error.value.status == 503
    assert rig.repo.records == before


def test_new_binding_never_trains_from_aggregates_before_its_own_start(history):
    rig, service, _ = history
    modify(rig, "deviceBindings", rig.point["active_binding_id"], valid_from=NOW.isoformat())
    result = service.analyze(rig.owner, rig.point["id"])
    assert result["prediction"] is None
    assert result["dataset"]["reason_counts"]["BEFORE_CURRENT_BINDING"] == 70


def test_zero_usage_is_not_missing_and_insufficient_data_is_explicit(history):
    rig, service, ids = history
    for key, _ in ids:
        modify(rig, "usageAggregates", key, observed_kwh="0")
    result = service.analyze(rig.owner, rig.point["id"])
    assert result["prediction"]["next_day_observed_kwh"] == "0.000000"
    no_history = Rig(MemoryRepository(), MemoryProjection(), at=NOW)
    empty = AnalysisService(no_history.repo, lambda: NOW).analyze(
        no_history.owner, no_history.point["id"]
    )
    assert empty["prediction"] is None and empty["dataset"]["eligible_days"] == 0


def test_current_tenancy_revocation_protects_evaluation_and_history_even_same_token(history):
    rig, service, _ = history
    tenant = Principal("tenant-a", Role.TENANT)
    invite = rig.management.create_invite(rig.owner, rig.property["id"], 24)
    request = rig.management.submit_join(tenant, invite["code"])
    lease = rig.management.decide_join(rig.owner, request["id"], True, [], [rig.point["id"]])
    saved = service.analyze(tenant, rig.point["id"], persist=True)
    assert saved["id"]
    rig.management.end_tenancy(rig.owner, lease["id"], 1, "Synthetic revocation")
    for op in [
        lambda: service.analyze(tenant, rig.point["id"]),
        lambda: service.analyze(tenant, rig.point["id"], persist=True),
        lambda: service.history(tenant, rig.point["id"], 10, None),
        lambda: service.analyze(Principal("other-owner", Role.OWNER), rig.point["id"]),
    ]:
        with pytest.raises(AppError) as error:
            op()
        assert error.value.status == 404


def test_future_and_today_bins_are_not_used_to_leak_or_invent_a_complete_day(history):
    rig, service, _ = history
    original = service.analyze(rig.owner, rig.point["id"])
    seed_history(rig.repo, rig.point, [999.0, 999.0], now=NOW + timedelta(days=2))
    assert service.analyze(rig.owner, rig.point["id"])["dataset"] == original["dataset"]


@pytest.mark.parametrize("limit", [0, 51, 100000])
def test_history_query_budget_is_bounded(history, limit):
    rig, service, _ = history
    with pytest.raises(AppError):
        service.history(rig.owner, rig.point["id"], limit, None)


def test_existing_scientific_decimal_aggregate_output_is_valid_not_missing_or_zero(history):
    rig, service, ids = history
    modify(rig, "usageAggregates", ids[-1][0], observed_kwh="1E-9")
    value = service.analyze(rig.owner, rig.point["id"])
    assert value["dataset"]["series"][-1]["observed_kwh"] == "1E-9"
    assert value["dataset"]["consecutive_days_through_yesterday"] == 70


@pytest.mark.parametrize("value", ["2026-12-01", "bad", None, "2026-11-30T16:00:00"])
def test_malformed_or_naive_period_is_excluded_not_interpreted_in_server_timezone(history, value):
    rig, service, ids = history
    modify(rig, "usageAggregates", ids[-1][0], interval_start=value)
    result = service.analyze(rig.owner, rig.point["id"])
    assert result["prediction"] is None
    assert result["dataset"]["series"][-1]["reason"] == "INCONSISTENT_INTERVAL"


def test_custom_rate_forecast_is_decimal_non_posting_and_changed_rate_keeps_prior_run_immutable(
    history,
):
    rig, service, _ = history
    original = service.analyze(rig.owner, rig.point["id"], persist=True)
    pricing = PricingService(rig.repo, lambda: NOW - timedelta(days=60))
    pricing.configure(
        rig.owner,
        rig.point["id"],
        {
            "mode": "CUSTOM_FIXED_RATE",
            "rate_rm_per_kwh": "0.123456",
            "effective_month": "2026-12",
            "expected_version": 0,
        },
    )
    before = deepcopy(rig.repo.records)
    result = service.analyze(rig.owner, rig.point["id"], persist=True)
    cost = result["estimated_cost"]
    expected = (
        Decimal(result["prediction"]["next_day_observed_kwh"]) * Decimal("0.123456")
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    assert cost["estimated_sen"] == int(expected * 100)
    assert cost["non_posting"] is True and result["non_posting"] is True
    assert cost["target"] == "EXPERIMENTAL_OBSERVED_USAGE_NOT_BILL_OR_WALLET_DEDUCTION"
    assert result["id"] != original["id"]
    for key, value in before.items():
        assert rig.repo.records[key] == value
    assert len(rig.records("analysisRuns")) == 2


def test_insights_are_grounded_in_this_points_two_observed_weeks_and_not_generic_savings(history):
    rig, service, _ = history
    seed_history(rig.repo, rig.point, [2.0] * 63 + [3.0] * 7)
    value = service.analyze(rig.owner, rig.point["id"])
    assert value["insight_method"] == "OBSERVED_PARTIAL_WEEK_COMPARISON_V1"
    assert "21.000000 observed allocated kWh" in value["insights"][0]
    assert "14.000000 kWh" in value["insights"][0]
    assert "not complete household consumption" in value["insights"][0]
    assert any("Recorded partial usage increased" in text for text in value["insights"])
    assert any("Missing days remain unknown" in text for text in value["insights"])
    assert all("RM" not in text for text in value["insights"])


def test_missing_week_is_unavailable_and_zero_week_is_not_divided_or_converted_to_missing(history):
    rig, service, ids = history
    seed_history(rig.repo, rig.point, [0.0] * 63 + [3.0] * 7)
    value = service.analyze(rig.owner, rig.point["id"])
    assert any("prior observed total is zero" in text for text in value["insights"])
    modify(rig, "usageAggregates", ids[-1][0], has_gaps=True)
    value = service.analyze(rig.owner, rig.point["id"])
    assert "two-week comparison is unavailable" in value["insights"][0]
    assert "missing days are not counted as zero" in value["insights"][0]


def test_insights_describe_actual_statistical_review_flags_without_fault_or_appliance_claim(
    history,
):
    rig, service, _ = history
    values = [5.0] * 70
    values[50] = 30.0
    seed_history(rig.repo, rig.point, values)
    value = service.analyze(rig.owner, rig.point["id"])
    assert len(value["anomalies"]) == 1
    assert any("1 historical statistical review flags" in text for text in value["insights"])
    assert any("not diagnoses" in text for text in value["insights"])
