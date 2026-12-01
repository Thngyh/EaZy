"""Temporal leakage, reproducibility, numeric faults and controlled evaluation."""

import math
from copy import deepcopy

import pytest

from eazy.analysis.model import anomalies, features, fit, forecast, metrics
from eazy.analysis.synthetic import SOURCE, daily_values


def test_actual_learned_ridge_is_fitted_and_evaluated_alongside_three_baselines():
    values = daily_values()
    result = forecast(values)
    assert result == forecast(values)
    assert SOURCE.startswith("SYNTHETIC_")
    assert set(result["held_out_test"]) == {
        "LAST_VALUE",
        "MOVING_MEAN_7",
        "SEASONAL_NAIVE_7",
        "RIDGE_REGRESSION",
    }
    assert len(result["evaluation_model"]["coefficients"]) == 4
    assert result["evaluation_model"] != result["next_day_model"]
    assert float(result["next_day_observed_kwh"]) >= 0
    assert result["target"] == "OBSERVED_ALLOCATED_DAILY_KWH_NOT_TOTAL_CONSUMPTION"
    assert result["prediction_interval"] is None and result["monthly_projection"] is None


def test_never_uses_future_test_values_for_scaling_fitting_or_method_selection():
    values = daily_values()
    original = forecast(values)
    split = original["split_indices"]
    changed = deepcopy(values)
    for at in range(split["test_targets"][0], len(values)):
        changed[at] += 100
    altered = forecast(changed)
    assert original["evaluation_model"] == altered["evaluation_model"]
    assert original["validation"] == altered["validation"]
    assert original["selected_method"] == altered["selected_method"]
    assert original["held_out_test"] != altered["held_out_test"]
    assert original["next_day_model"] != altered["next_day_model"]


def test_features_only_use_prior_seven_days_and_fit_only_prefix():
    values = daily_values()
    assert features(values, 7) == [values[6], values[0], sum(values[:7]) / 7]
    trained = fit(values, 30)
    values[30:] = [999.0] * (len(values) - 30)
    assert trained == fit(values, 30)
    assert math.isfinite(trained.predict(values, 30))


def test_zero_targets_are_valid_observations_but_not_mape_divisors():
    result = forecast([0.0] * 42)
    assert result["next_day_observed_kwh"] == "0.000000"
    assert result["selected_method"] == "LAST_VALUE"
    for report in result["held_out_test"].values():
        assert report["mape_percent"] is None
        assert report["mape_excluded_near_zero"] == report["count"]
        assert float(report["mae_kwh"]) == 0
    assert metrics([0, 2], [1, 4])["mape_percent"] == "100.000000"


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1, True, 1e10])
def test_forecast_fails_closed_on_invalid_or_unbounded_evidence(value):
    with pytest.raises(ValueError):
        forecast([1.0] * 41 + [value])


@pytest.mark.parametrize("count", [0, 7, 41, 91])
def test_insufficient_or_unbounded_history_is_never_an_invented_forecast(count):
    with pytest.raises(ValueError):
        forecast([1.0] * count)


def test_constant_data_is_numerically_stable_and_baseline_wins_a_true_tie():
    result = forecast([5.0] * 70)
    assert result["selected_method"] == "LAST_VALUE"
    assert result["next_day_observed_kwh"] == "5.000000"
    assert result["evaluation_model"]["scale"] == ["1.000000"] * 3


def test_statistical_anomaly_is_causal_and_not_an_appliance_or_ml_fault_claim():
    values = [5.0] * 40
    values[20] = 20.0
    result = anomalies(values)
    assert [event["index"] for event in result] == [20]
    assert result[0]["category"] == "STATISTICAL_ANOMALY"
    original = deepcopy(result)
    values[30:] = [999.0] * 10
    assert [event for event in anomalies(values) if event["index"] <= 20] == original
    values[19] = None
    assert not any(event["index"] == 20 for event in anomalies(values))


def test_synthetic_detection_matrix_reports_all_labels_and_does_not_treat_missing_as_zero():
    values = [5.0] * 70
    labelled = {20, 45, 65}
    for at in labelled:
        values[at] = 30.0
    detected = {event["index"] for event in anomalies(values)}
    tp, fp, fn = len(detected & labelled), len(detected - labelled), len(labelled - detected)
    assert (tp, fp, fn) == (3, 0, 0)  # Controlled labels only, no real sensitivity claim.
    assert tp / (tp + fp) == tp / (tp + fn) == 1
    assert anomalies([None] * 70) == []
    assert anomalies([0.0] * 70) == []


def test_benign_weekly_peaks_are_not_anomalies_but_new_weekday_spikes_still_are():
    values = [float([2, 2, 2, 2, 2, 8, 10][i % 7]) for i in range(70)]
    assert anomalies(values) == []
    values[48] = 30.0  # A new spike above the previous two matching weekdays.
    result = anomalies(values)
    assert [event["index"] for event in result] == [48]
    assert result[0]["past_same_weekday_max_kwh"] == "10.000000"


def test_seasonal_guard_still_has_no_access_to_future_weekday_values():
    values = [float([2, 3, 2, 4, 3, 8, 10][i % 7]) for i in range(70)]
    values[34] = 40.0
    first = anomalies(values)
    values[35:] = [999.0] * 35
    assert [event for event in anomalies(values) if event["index"] <= 34] == first
