"""Explicit synthetic aggregate fixtures, not a physical/ingestion acceptance claim."""

from datetime import UTC, datetime, timedelta

from eazy.analysis.synthetic import daily_values
from eazy.management.service import digest
from eazy.telemetry.aggregation import aggregate_key, bounds

NOW = datetime(2026, 12, 1, 4, tzinfo=UTC)


def seed_history(repository, point, values=None, now=NOW):
    values = daily_values() if values is None else values
    today = bounds(now, "day")[0]
    identifiers = []
    for index in range(len(values)):
        day = today - timedelta(days=len(values) - index)
        key = aggregate_key(point["id"], "day", day)
        identifiers.append((key, digest("synthetic-analysis-fixture:" + key)))

    def seed(tx):
        for index, value in enumerate(values):
            day = today - timedelta(days=len(values) - index)
            key, checkpoint = identifiers[index]
            tx.put(
                "acceptedReadings",
                checkpoint,
                {
                    "id": checkpoint,
                    "binding_id": point["active_binding_id"],
                    "monitoring_point_id": point["id"],
                    "quality": "ACCEPTED",
                    "provenance": "LOCAL_SIMULATOR",
                    "data_origin": "SIMULATED",
                    "fixture_only": True,
                },
            )
            tx.put(
                "usageAggregates",
                key,
                {
                    "id": key,
                    "monitoring_point_id": point["id"],
                    "interval": "day",
                    "interval_start": day.isoformat(),
                    "interval_end": (day + timedelta(days=1)).isoformat(),
                    "local_label": bounds(day, "day")[2],
                    "observed_kwh": format(value, ".6f"),
                    "quality": "PARTIAL",
                    "complete": False,
                    "has_unallocated": False,
                    "has_gaps": False,
                    "baseline_count": 0,
                    "delta_count": 1,
                    "revision": 1,
                    "last_checkpoint_id": checkpoint,
                    "policy_version": "observed-contained-v1",
                    "fixture_only": True,
                },
            )

    repository.run(seed)
    return identifiers
