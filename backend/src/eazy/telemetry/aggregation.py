"""No estimation: allocate a delta only when wholly contained in a calendar bin."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from eazy.management.ports import Record, UnitOfWork
from eazy.telemetry.models import Interval
from eazy.telemetry.sources import PZEM_PILOT, aggregate_collection

ZONE = ZoneInfo("Asia/Kuala_Lumpur")
POLICY = "observed-contained-v1"


def bounds(at: datetime, interval: Interval) -> tuple[datetime, datetime, str]:
    local = at.astimezone(ZONE)
    start = local.replace(minute=0, second=0, microsecond=0)
    if interval != "hour":
        start = start.replace(hour=0)
    if interval == "month":
        start = start.replace(day=1)
        end = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        label = start.strftime("%Y-%m")
    elif interval == "day":
        end = start + timedelta(days=1)
        label = start.strftime("%Y-%m-%d")
    else:
        end = start + timedelta(hours=1)
        label = start.strftime("%Y-%m-%d %H:00 +08:00")
    return start.astimezone(UTC), end.astimezone(UTC), label


def aggregate_key(point: str, interval: Interval, start: datetime) -> str:
    # Lexical keys support bounded point+granularity range queries without a scan.
    return f"{point}_{interval}_{start.strftime('%Y%m%dT%H%M%S')}"


def apply_checkpoint(tx: UnitOfWork, checkpoint: Record, previous: Record | None) -> Record:
    """Called exactly once with checkpoint creation, inside the same transaction."""
    at = datetime.fromisoformat(checkpoint["measured_at"])
    prior_at = datetime.fromisoformat(previous["measured_at"]) if previous else None
    source = checkpoint["provenance"]
    collection = aggregate_collection(source)
    allocations: Record = {}
    for interval in ("hour", "day", "month"):
        start, end, label = bounds(prior_at or at, interval)
        # A delta ending exactly at the next boundary is still wholly in the prior bin.
        contained = prior_at is not None and at <= end
        keys = [(start, end, label)]
        if previous and not contained:
            last = bounds(at - timedelta(microseconds=1), interval)
            if last[0] != start:
                keys.append(last)
        allocations[interval] = {
            "status": "BASELINE" if not previous else "ALLOCATED" if contained else "UNALLOCATED",
            "aggregate_id": aggregate_key(checkpoint["monitoring_point_id"], interval, start)
            if contained
            else None,
        }
        for bin_start, bin_end, bin_label in keys:
            key = aggregate_key(checkpoint["monitoring_point_id"], interval, bin_start)
            old = tx.get(collection, key)
            value = old or {
                "id": key,
                "monitoring_point_id": checkpoint["monitoring_point_id"],
                "interval": interval,
                "interval_start": bin_start.isoformat(),
                "interval_end": bin_end.isoformat(),
                "local_label": bin_label,
                "observed_kwh": "0",
                "quality": "PARTIAL",
                "complete": False,
                "has_unallocated": False,
                "has_gaps": False,
                "baseline_count": 0,
                "delta_count": 0,
                "revision": 0,
                "policy_version": POLICY,
            }
            unknown_history = value.get("billing_history_unknown", False) or (
                "billable_kwh" not in value and value["has_gaps"]
            )
            prior_billable: str = (
                value["billable_kwh"]
                if "billable_kwh" in value
                else ("0" if unknown_history else value["observed_kwh"])
            )
            prior_eligible_count: int = (
                value["eligible_delta_count"]
                if "eligible_delta_count" in value
                else (0 if unknown_history else value["delta_count"])
            )
            eligible = contained and "GAP" not in checkpoint["flags"]
            value = {
                **value,
                "observed_kwh": str(
                    Decimal(value["observed_kwh"])
                    + (Decimal(checkpoint["delta_kwh"]) if contained else Decimal(0))
                ),
                "has_unallocated": value["has_unallocated"]
                or (previous is not None and not contained),
                "has_gaps": value["has_gaps"] or "GAP" in checkpoint["flags"],
                "billable_kwh": str(
                    Decimal(prior_billable)
                    + (Decimal(checkpoint["delta_kwh"]) if eligible else Decimal(0))
                ),
                "eligible_delta_count": prior_eligible_count + int(eligible),
                "billing_history_unknown": unknown_history,
                "gap_count": value.get("gap_count", 0) + int("GAP" in checkpoint["flags"]),
                "unallocated_count": value.get("unallocated_count", 0)
                + int(previous is not None and not contained),
                "baseline_count": value["baseline_count"] + int(previous is None),
                "delta_count": value["delta_count"] + int(contained),
                "revision": value["revision"] + 1,
                "last_checkpoint_id": checkpoint["id"],
                "updated_at": checkpoint["received_at"],
            }
            if source == PZEM_PILOT:
                value.update({"provenance": source, "billing_eligible": False})
                origin = checkpoint.get("data_origin", "UNVERIFIED_DEVICE")
                value["data_origin"] = (
                    "MIXED_UNVERIFIED"
                    if old and old.get("data_origin", "UNVERIFIED_DEVICE") != origin
                    else origin
                )
            tx.put(collection, key, value)
    return allocations
