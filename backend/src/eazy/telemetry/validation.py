"""Counter/timestamp validation independent of transport and storage."""

from datetime import datetime, timedelta
from decimal import Decimal

from eazy.management.ports import Record
from eazy.telemetry.models import Observation

FRESH_SECONDS = 120  # Local display policy, not a measured hardware sampling guarantee.
MAX_AGE = timedelta(days=90)


def validate_continuity(
    reading: Observation,
    now: datetime,
    binding: Record,
    previous: Record | None,
    blocked: bool,
) -> tuple[str | None, list[str]]:
    reason = validate_time(reading.measured_at, now, binding)
    if reason:
        return reason, []
    if blocked:
        return "EPOCH_QUARANTINED", []
    if reading.power_w > reading.voltage_v * reading.current_a + Decimal("1"):
        return "CONFLICTING_ELECTRICAL_VALUES", []
    flags = ["STALE"] if (now - reading.measured_at).total_seconds() > FRESH_SECONDS else []
    if previous:
        if reading.sequence <= previous["sequence"]:
            return "OUT_OF_ORDER_SEQUENCE", flags
        prior_at = datetime.fromisoformat(previous["measured_at"])
        if reading.measured_at <= prior_at:
            return "OUT_OF_ORDER_TIMESTAMP", flags
        if reading.cumulative_kwh < Decimal(previous["cumulative_kwh"]):
            return "COUNTER_DECREASE", flags
        if (
            reading.sequence != previous["sequence"] + 1
            or (reading.measured_at - prior_at).total_seconds() > FRESH_SECONDS
        ):
            flags.append("GAP")
    else:
        flags.append("BASELINE")
    return None, flags


def validate_time(at: datetime, now: datetime, binding: Record) -> str | None:
    if at > now:
        return "FUTURE_TIMESTAMP"
    if at < datetime.fromisoformat(binding["valid_from"]):
        return "BEFORE_BINDING"
    if now - at > MAX_AGE:
        return "TOO_OLD"
    return None


def binding_matches(
    device: Record | None, binding: Record, point: Record | None, device_id: str, epoch: str
) -> bool:
    return bool(
        device
        and point
        and device["owner_uid"] == point["owner_uid"] == binding["owner_uid"]
        and device["provisioning_status"] == "LOCAL_TEST_ONLY"
        and device["active_binding_id"] == point["active_binding_id"] == binding["id"]
        and binding["status"] == "ACTIVE"
        and binding["property_id"] == point["property_id"]
        and binding["device_id"] == device_id
        and binding["monitoring_point_id"] == point["id"]
        and binding["energy_epoch"] == epoch
    )
