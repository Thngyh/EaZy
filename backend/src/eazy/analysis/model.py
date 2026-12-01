"""Small reproducible learned model and baselines, without new dependencies.

The target is observed allocated daily kWh, NOT complete daily consumption.
Fixed chronological train/validation/test splits; held-out test never selects
the method. Missing dates are handled before this module, never filled with zero.
Floating-point arithmetic is confined to advisory statistics, never money.
"""

import math
from dataclasses import dataclass
from statistics import mean, median, pstdev

VERSION = "observed-daily-ridge-v1"
MIN_DAYS = 42
MAX_DAYS = 90
FEATURES = ("lag_1", "lag_7", "mean_previous_7")
METHODS = ("LAST_VALUE", "MOVING_MEAN_7", "SEASONAL_NAIVE_7", "RIDGE_REGRESSION")
RIDGE = 1.0


def text(value: float) -> str:
    if not math.isfinite(value):
        raise ValueError("Non-finite analysis result")
    return format(value, ".6f")


def features(values: list[float], at: int) -> list[float]:
    if not 7 <= at <= len(values):
        raise ValueError("Seven prior days required")
    return [values[at - 1], values[at - 7], mean(values[at - 7 : at])]


def solve(matrix: list[list[float]], target: list[float]) -> list[float]:
    """Pivoted elimination of the fixed four-dimensional ridge normal equation."""
    size = len(target)
    rows = [list(row) + [value] for row, value in zip(matrix, target, strict=True)]
    for column in range(size):
        pivot = max(range(column, size), key=lambda row: abs(rows[row][column]))
        rows[column], rows[pivot] = rows[pivot], rows[column]
        divisor = rows[column][column]
        if abs(divisor) < 1e-12:
            raise ValueError("Singular analysis fit")
        rows[column] = [value / divisor for value in rows[column]]
        for row in range(size):
            if row != column:
                factor = rows[row][column]
                rows[row] = [a - factor * b for a, b in zip(rows[row], rows[column], strict=True)]
    return [row[-1] for row in rows]


@dataclass(frozen=True)
class Ridge:
    center: tuple[float, ...]
    scale: tuple[float, ...]
    coefficients: tuple[float, ...]

    def predict(self, values: list[float], at: int) -> float:
        row = [1.0] + [
            (value - center) / scale
            for value, center, scale in zip(
                features(values, at), self.center, self.scale, strict=True
            )
        ]
        value = sum(a * b for a, b in zip(row, self.coefficients, strict=True))
        if not math.isfinite(value):
            raise ValueError("Non-finite fit")
        return max(0.0, value)  # Documented nonnegative advisory energy projection.


def fit(values: list[float], stop: int) -> Ridge:
    if not 14 <= stop <= len(values) <= MAX_DAYS:
        raise ValueError("Bounded training data required")
    rows = [features(values, at) for at in range(7, stop)]
    center = tuple(mean(row[i] for row in rows) for i in range(3))
    scale = tuple(pstdev(row[i] for row in rows) or 1.0 for i in range(3))
    design = [
        [1.0] + [(v - c) / s for v, c, s in zip(row, center, scale, strict=True)] for row in rows
    ]
    matrix = [
        [
            sum(row[i] * row[j] for row in design) + (RIDGE if i == j and i else 0.0)
            for j in range(4)
        ]
        for i in range(4)
    ]
    target = [
        sum(row[i] * y for row, y in zip(design, values[7:stop], strict=True)) for i in range(4)
    ]
    return Ridge(center, scale, tuple(solve(matrix, target)))


def predict(method: str, model: Ridge, values: list[float], at: int) -> float:
    if method == "LAST_VALUE":
        return values[at - 1]
    if method == "MOVING_MEAN_7":
        return mean(values[at - 7 : at])
    if method == "SEASONAL_NAIVE_7":
        return values[at - 7]
    if method == "RIDGE_REGRESSION":
        return model.predict(values, at)
    raise ValueError("Unknown analysis method")


def metrics(actual: list[float], predicted: list[float]) -> dict[str, object]:
    if not actual or len(actual) != len(predicted):
        raise ValueError("Paired observations required")
    absolute = [abs(a - p) for a, p in zip(actual, predicted, strict=True)]
    percentages = [
        abs(a - p) / abs(a) * 100 for a, p in zip(actual, predicted, strict=True) if abs(a) >= 1e-6
    ]
    return {
        "mae_kwh": text(mean(absolute)),
        "rmse_kwh": text(math.sqrt(mean(error**2 for error in absolute))),
        "mape_percent": text(mean(percentages)) if percentages else None,
        "mape_excluded_near_zero": len(actual) - len(percentages),
        "count": len(actual),
    }


def forecast(values: list[float]) -> dict[str, object]:
    if not MIN_DAYS <= len(values) <= MAX_DAYS or any(
        isinstance(v, bool) or not math.isfinite(v) or not 0 <= v <= 1e9 for v in values
    ):
        raise ValueError("42–90 bounded finite nonnegative consecutive daily observations required")
    samples = len(values) - 7
    train_end = 7 + samples * 3 // 5
    validation_end = train_end + samples // 5
    model = fit(values, train_end)
    validation = {}
    held_out = {}
    for method in METHODS:
        validation[method] = metrics(
            values[train_end:validation_end],
            [predict(method, model, values, at) for at in range(train_end, validation_end)],
        )
        held_out[method] = metrics(
            values[validation_end:],
            [predict(method, model, values, at) for at in range(validation_end, len(values))],
        )
    # Validation only; tie goes to the first simpler baseline, never to test MAE.
    selected = min(METHODS, key=lambda method: float(str(validation[method]["mae_kwh"])))
    final = fit(values, len(values))
    return {
        "version": VERSION,
        "selected_method": selected,
        "next_day_observed_kwh": text(predict(selected, final, values, len(values))),
        "target": "OBSERVED_ALLOCATED_DAILY_KWH_NOT_TOTAL_CONSUMPTION",
        "features": list(FEATURES),
        "ridge_alpha": text(RIDGE),
        "random_seed": None,
        "deterministic": True,
        "selection": "VALIDATION_MAE_BASELINE_FIRST_TIES",
        "evaluation": "CHRONOLOGICAL_FIXED_FIT_ROLLING_ONE_DAY_OBSERVED_LAGS",
        "split_indices": {
            "lag_context": [0, 7],
            "train_targets": [7, train_end],
            "validation_targets": [train_end, validation_end],
            "test_targets": [validation_end, len(values)],
        },
        "validation": validation,
        "held_out_test": held_out,
        "evaluation_model": {
            "center": [text(v) for v in model.center],
            "scale": [text(v) for v in model.scale],
            "coefficients": [text(v) for v in model.coefficients],
        },
        "next_day_model": {
            "refit_through_index_exclusive": len(values),
            "center": [text(v) for v in final.center],
            "scale": [text(v) for v in final.scale],
            "coefficients": [text(v) for v in final.coefficients],
        },
        "prediction_interval": None,
        "monthly_projection": None,
        "limitation": (
            "Partial observed inputs; no calibrated uncertainty or real-world accuracy claim."
        ),
    }


def anomalies(values: list[float | None]) -> list[dict[str, object]]:
    """Causal median/MAD with prior-week guards; STATISTICAL, not an ML detector.

    The original unseasonal14-day method produced16 false positives in56 benign
    weekly evaluation days. The guard requires a rise above both prior same-weekday
    observations as well as the robust rolling center. This is not proof of faults
    or real-world sensitivity, and repeating weekly abnormalities can be missed.
    """
    if len(values) > MAX_DAYS:
        raise ValueError("Bounded analysis window required")
    result = []
    for at, value in enumerate(values):
        if at < 14 or value is None:
            continue
        previous = values[at - 14 : at]
        if any(v is None for v in previous):
            continue
        past = [float(v) for v in previous if v is not None]
        if any(not math.isfinite(v) or v < 0 for v in [*past, value]):
            raise ValueError("Finite nonnegative observations required")
        center = median(past)
        mad = median(abs(v - center) for v in past)
        threshold = max(0.1, 6 * 1.4826 * mad)
        guarded_center = max(center, past[-7], past[-14])
        if value - guarded_center > threshold:
            result.append(
                {
                    "index": at,
                    "category": "STATISTICAL_ANOMALY",
                    "method": "CAUSAL_MEDIAN_MAD_WEEKLY_GUARD_14_V2",
                    "observed_kwh": text(value),
                    "past_median_kwh": text(center),
                    "past_same_weekday_max_kwh": text(max(past[-7], past[-14])),
                    "threshold_above_median_kwh": text(threshold),
                    "window_days": 14,
                    "interpretation": (
                        "Review unusual observed usage; not a fault or appliance diagnosis."
                    ),
                }
            )
    return result
