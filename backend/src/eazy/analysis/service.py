"""Per-point read-only analysis and explicit immutable local evaluation evidence.

Reads existing aggregates without changing their PARTIAL/complete:false quality.
No collection is relabelled financially eligible. No cross-household training,
imputation, paid service, background task, permission write or actuator reference.
"""

import hashlib
import json
import re
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from eazy.analysis.model import MAX_DAYS, MIN_DAYS, VERSION, anomalies, forecast
from eazy.domain import AppError, Principal
from eazy.management.ports import ManagementRepository, Record, UnitOfWork
from eazy.management.service import ManagementService, digest
from eazy.pricing.service import checked_rate, current_rate, effective_rows, month_at
from eazy.telemetry.aggregation import aggregate_key, bounds
from eazy.telemetry.sources import (
    aggregate_collection,
    binding_origin,
    binding_source,
    epoch_collection,
)


def interval_matches(row: Record, key: str, day: datetime) -> bool:
    try:
        return (
            row.get("monitoring_point_id") == key
            and row.get("interval") == "day"
            and datetime.fromisoformat(row["interval_start"]) == day
            and datetime.fromisoformat(row["interval_end"]) == day + timedelta(days=1)
        )
    except (KeyError, TypeError, ValueError):
        return False


def aggregate_number(value: object) -> Decimal:
    # Existing Decimal aggregation can legitimately serialize1E-9. External
    # observation input remains strict fixed-point; that API is not changed.
    if not isinstance(value, str) or len(value) > 40 or not re.fullmatch(r"[0-9.E+\-]+", value):
        raise ValueError("Invalid stored aggregate")
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise ValueError("Invalid stored aggregate") from None
    exponent = number.as_tuple().exponent
    if (
        not number.is_finite()
        or number < 0
        or not isinstance(exponent, int)
        or not -9 <= exponent <= 12
    ):
        raise ValueError("Invalid stored aggregate precision")
    return number


INSIGHT_METHOD = "OBSERVED_PARTIAL_WEEK_COMPARISON_V1"


def point_insights(daily: list[Record], unusual: list[Record]) -> list[str]:
    """Descriptive scoped evidence, not household totals or guaranteed savings."""
    messages = []
    previous, recent = daily[-14:-7], daily[-7:]
    if len(previous) == len(recent) == 7 and all(
        row["observed_kwh"] is not None for row in [*previous, *recent]
    ):
        before = sum((aggregate_number(row["observed_kwh"]) for row in previous), Decimal(0))
        after = sum((aggregate_number(row["observed_kwh"]) for row in recent), Decimal(0))
        messages.append(
            f"The final seven days contain {format(after, 'f')} observed allocated kWh; "
            f"the preceding seven contain {format(before, 'f')} kWh. "
            "These are partial observations, not complete household consumption; "
            "compare only if reporting coverage was comparable."
        )
        if before == 0:
            messages.append(
                "The prior observed total is zero; no percentage increase is calculated."
            )
        elif after > before:
            messages.append(
                "Recorded partial usage increased. Review changes in reporting and unnecessary "
                "consumption where safe; no cause or savings amount is inferred."
            )
    else:
        messages.append(
            "A reliable two-week comparison is unavailable because observations are missing "
            "or ineligible; missing days are not counted as zero."
        )
    available = [row for row in recent if row["observed_kwh"] is not None]
    if available:
        peak = max(available, key=lambda row: aggregate_number(row["observed_kwh"]))
        messages.append(
            f"Among available partial observations in the final seven days, {peak['date']} "
            f"has the highest recorded value ({peak['observed_kwh']} kWh). "
            "Missing days remain unknown; this does not identify an appliance or the actual peak."
        )
    if unusual:
        messages.append(
            f"There are {len(unusual)} historical statistical review flags in this point's "
            "eligible window; they are not diagnoses of a fault or dangerous condition."
        )
    messages.append(
        "No guaranteed savings, credit-depletion estimate or electricity command is produced."
    )
    return messages


class AnalysisService:
    def __init__(
        self, repository: ManagementRepository, clock: Callable[[], datetime] | None = None
    ):
        self.repository = repository
        self.management = ManagementService(repository)
        self.clock = clock or (lambda: datetime.now(UTC))

    def access(self, actor: Principal, key: str) -> Record:
        self.repository.run(
            lambda tx: self.management.authorized(tx, actor, "monitoring_point", key)
        )
        return {"authorized": True}

    def analyze(self, actor: Principal, key: str, *, persist: bool = False) -> Record:
        now = self.clock().astimezone(UTC)

        def read(tx: UnitOfWork) -> Record:
            point = self.management.authorized(tx, actor, "monitoring_point", key)
            bid = point["active_binding_id"]
            binding = tx.get("deviceBindings", bid) if bid else None
            source, origin = binding_source(binding), binding_origin(binding)
            epoch = tx.get(epoch_collection(source), binding["energy_epoch"]) if binding else None
            today = bounds(now, "day")[0]
            first = today - timedelta(days=MAX_DAYS)
            daily: list[Record] = []
            values: list[float | None] = []
            reasons: Counter[str] = Counter()
            found = 0
            for index in range(MAX_DAYS):
                day = first + timedelta(days=index)
                row = tx.get(aggregate_collection(source), aggregate_key(key, "day", day))
                reason = "MISSING"
                value = None
                if row is not None:
                    found += 1
                    if not binding:
                        reason = "NO_ACTIVE_BINDING"
                    elif epoch and epoch["blocked"]:
                        reason = "QUARANTINED_EPOCH"
                    elif day < datetime.fromisoformat(binding["valid_from"]):
                        reason = "BEFORE_CURRENT_BINDING"
                    elif not interval_matches(row, key, day):
                        reason = "INCONSISTENT_INTERVAL"
                    elif row.get("has_gaps") or row.get("has_unallocated"):
                        reason = "GAP_OR_UNALLOCATED"
                    elif (
                        row.get("quality") != "PARTIAL"
                        or row.get("complete") is not False
                        or row.get("has_gaps") is not False
                        or row.get("has_unallocated") is not False
                        or type(row.get("delta_count")) is not int
                    ):
                        reason = "UNKNOWN_QUALITY"
                    elif not row.get("delta_count"):
                        reason = "BASELINE_ONLY"
                    elif row.get("data_origin", origin) != origin or origin == "MIXED_UNVERIFIED":
                        reason = "MIXED_ORIGIN"
                    else:
                        checkpoint = tx.get("acceptedReadings", row["last_checkpoint_id"])
                        if (
                            not checkpoint
                            or checkpoint.get("binding_id") != bid
                            or checkpoint.get("monitoring_point_id") != key
                            or checkpoint.get("provenance") != source
                        ):
                            reason = "OTHER_BINDING_OR_MISSING_CHECKPOINT"
                        elif checkpoint.get("quality") != "ACCEPTED":
                            reason = "NOT_ACCEPTED"
                        else:
                            try:
                                number = aggregate_number(row["observed_kwh"])
                            except (ValueError, KeyError):
                                raise AppError(
                                    "INVALID_ANALYSIS_EVIDENCE", "Stored usage is invalid.", 503
                                ) from None
                            if number > Decimal("1000000000"):
                                reason = "ANALYSIS_NUMERIC_BOUND"
                            else:
                                value, reason = float(number), "OBSERVED_PARTIAL"
                reasons[reason] += 1
                daily.append(
                    {
                        "date": bounds(day, "day")[2],
                        "observed_kwh": row["observed_kwh"] if value is not None and row else None,
                        "reason": reason,
                        "complete": False,
                        "aggregate_revision": row.get("revision") if row else None,
                        "last_checkpoint_id": row.get("last_checkpoint_id") if row else None,
                    }
                )
                values.append(value)
            tail: list[float] = []
            for value in reversed(values):
                if value is None:
                    break
                tail.append(value)
            tail.reverse()
            dataset_hash = hashlib.sha256(
                json.dumps(
                    {
                        "point": key,
                        "binding": bid,
                        "source": source,
                        "origin": origin,
                        "daily": daily,
                    },
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode()
            ).hexdigest()
            prediction = forecast(tail) if len(tail) >= MIN_DAYS else None
            unusual = anomalies(values)
            for event in unusual:
                event["date"] = daily[int(str(event["index"]))]["date"]
            result: Record = {
                "monitoring_point_id": key,
                "binding_id": bid,
                "version": VERSION,
                "insight_method": INSIGHT_METHOD,
                "advisory_only": True,
                "non_posting": True,
                "provenance": source,
                "data_origin": origin,
                "status": "AVAILABLE_EXPERIMENTAL" if prediction else "INSUFFICIENT_HISTORY",
                "target": "OBSERVED_ALLOCATED_DAILY_KWH_NOT_TOTAL_CONSUMPTION",
                "evaluated_at": now.isoformat(),
                "forecast_date": bounds(today, "day")[2],
                "forecast_horizon": "NEXT_UNOBSERVED_LOCAL_DAY_FROM_YESTERDAY",
                "dataset": {
                    "sha256": dataset_hash,
                    "source_collection": aggregate_collection(source),
                    "window_days": MAX_DAYS,
                    "aggregates_found": found,
                    "eligible_days": sum(v is not None for v in values),
                    "consecutive_days_through_yesterday": len(tail),
                    "minimum_training_days": MIN_DAYS,
                    "reason_counts": dict(reasons),
                    "series": daily,
                    "coverage": "PARTIAL_UNVERIFIED_NOT_TOTAL_USAGE",
                    "imputation": "NONE",
                    "households_combined": False,
                },
                "prediction": prediction,
                "anomalies": unusual,
                "estimated_cost": None,
                "cost_unavailable_reason": "NO_FORECAST",
                "insights": point_insights(daily, unusual),
                "limitations": [
                    "All aggregate coverage remains partial; missing readings are never zero.",
                    "Synthetic development evaluation does not establish real-world accuracy.",
                    "No monthly extrapolation, calibrated interval or credit-depletion estimate.",
                ],
            }
            if prediction:
                rows = effective_rows(tx, tx.get("pricingPolicies", key))
                rate = current_rate(rows, month_at(today))
                result["cost_unavailable_reason"] = "NO_VERIFIED_CUSTOM_RATE"
                if rate and rate["mode"] == "CUSTOM_FIXED_RATE":
                    amount = (
                        Decimal(str(prediction["next_day_observed_kwh"]))
                        * Decimal(checked_rate(rate["rate_rm_per_kwh"]))
                    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                    result["estimated_cost"] = {
                        "estimated_sen": int(amount * 100),
                        "rate_rm_per_kwh": rate["rate_rm_per_kwh"],
                        "rate_version_id": rate["id"],
                        "target": "EXPERIMENTAL_OBSERVED_USAGE_NOT_BILL_OR_WALLET_DEDUCTION",
                        "non_posting": True,
                    }
                    result["cost_unavailable_reason"] = None
            if persist:
                rate_id = (
                    result["estimated_cost"]["rate_version_id"]
                    if result["estimated_cost"]
                    else "NONE"
                )
                run_id = digest(
                    f"analysis:{key}:{dataset_hash}:{VERSION}:{INSIGHT_METHOD}:{rate_id}"
                )
                # Read before the buffered create. No external side effects in retries.
                previous = tx.get("analysisRuns", run_id)
                if previous:
                    return previous
                result["id"] = run_id
                tx.create("analysisRuns", run_id, result)
            return result

        return self.repository.run(read)

    def history(self, actor: Principal, key: str, limit: int, cursor: str | None) -> Record:
        if not 1 <= limit <= 50:
            raise AppError("INVALID_LIMIT", "Use at most 50 evaluations per page.", 422)

        def read(tx: UnitOfWork) -> Record:
            self.management.authorized(tx, actor, "monitoring_point", key)
            rows = tx.find(
                "analysisRuns", {"monitoring_point_id": key}, limit=limit + 1, after=cursor
            )
            return {
                "items": rows[:limit],
                "next_cursor": rows[limit - 1]["id"] if len(rows) > limit else None,
                "order": "STABLE_EVENT_ID_NOT_CHRONOLOGICAL",
            }

        return self.repository.run(read)
