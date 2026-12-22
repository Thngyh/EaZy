"""Reproducible synthetic-only forecasting/anomaly evaluation, without cloud IO."""

import argparse
import hashlib
import json
import platform
from pathlib import Path

from eazy.analysis.model import VERSION, anomalies, forecast
from eazy.analysis.synthetic import SEED, SOURCE, daily_values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Refusing to overwrite earlier evaluation evidence")
    datasets = {
        "controlled_autoregression": daily_values(),
        "constant": [5.0] * 70,
        "weekly_baseline": [float([2, 3, 2, 4, 3, 8, 10][i % 7]) for i in range(70)],
    }
    forecasts = {}
    for name, values in datasets.items():
        forecasts[name] = {
            "source": SOURCE
            if name == "controlled_autoregression"
            else "SYNTHETIC_" + name.upper(),
            "seed": SEED if name == "controlled_autoregression" else None,
            "values_kwh": values,
            "dataset_sha256": hashlib.sha256(
                json.dumps(values, separators=(",", ":")).encode()
            ).hexdigest(),
            "result": forecast(values),
        }
    spikes = [5.0] * 70
    labels = {20, 45, 65}
    for index in labels:
        spikes[index] = 30.0
    cases = [
        ("controlled_flat_with_spikes", spikes, labels),
        (
            "benign_weekly_load_changes",
            [float([2, 2, 2, 2, 2, 8, 10][i % 7]) for i in range(70)],
            set(),
        ),
        ("zero_usage_is_not_offline", [0.0] * 70, set()),
    ]
    weekly_spike = [float([2, 2, 2, 2, 2, 8, 10][i % 7]) for i in range(70)]
    weekly_spike[48] = 30.0
    cases.append(("new_spike_above_weekly_load", weekly_spike, {48}))
    detection = {}
    for name, values, truth in cases:
        detected = {int(str(event["index"])) for event in anomalies(values)}
        eligible = set(range(14, len(values)))
        labelled = truth & eligible
        tp, fp, fn = len(detected & labelled), len(detected - labelled), len(labelled - detected)
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        detection[name] = {
            "source": "SYNTHETIC_CONTROLLED_LABELS_NOT_REAL_FAULTS",
            "values_kwh": values,
            "labels": sorted(truth),
            "detected": sorted(detected),
            "warmup_excluded": 14,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": len(eligible) - tp - fp - fn,
            "precision": precision,
            "recall": recall,
            "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
            "sample_detection_latency_days": 0 if tp else None,
        }
    source = Path(__file__).resolve().parents[1] / "src/eazy/analysis/model.py"
    result = {
        "classification": "SYNTHETIC_SOFTWARE_EVALUATION_ONLY",
        "version": VERSION,
        "model_source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "forecasting": forecasts,
        "statistical_detection": detection,
        "limitations": [
            "No measured or private household data was obtained.",
            "Fixed synthetic recurrence is not evidence of real-world predictive accuracy.",
            "Prior-week guarding reduces benign weekly flags but can miss recurring abnormalities.",
            "No detection result is a safety fault, appliance identity or actuator instruction.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps(
            {
                "classification": result["classification"],
                "forecast_methods_selected": {
                    name: value["result"]["selected_method"] for name, value in forecasts.items()
                },
                "detection": {
                    name: {key: value[key] for key in ("tp", "fp", "fn", "tn")}
                    for name, value in detection.items()
                },
            }
        )
    )


if __name__ == "__main__":
    main()
