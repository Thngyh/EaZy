"""Non-posting Custom pricing and observed-usage preview.

Explicit invariant: reads never discover wallets, create obligations or write evidence.
Only Owner pricing changes write pricingPolicies and immutable rateVersions.
"""

import re
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation, localcontext
from zoneinfo import ZoneInfo

from eazy.domain import AppError, Principal
from eazy.management.contention import run_contended
from eazy.management.ports import ManagementRepository, Record, UnitOfWork
from eazy.management.service import ManagementService, digest
from eazy.pricing.tariff import (
    AFA_NOTICE,
    BASE_SOURCE,
    EEI_SOURCE,
    FIRST_MONTH,
    KWTBB_SOURCE,
    LAST_MONTH,
    PROTECTION_SOURCE,
    SST_SOURCE,
    TNB_ALGORITHM,
    tnb_cost,
)
from eazy.telemetry.aggregation import aggregate_key, bounds
from eazy.telemetry.sources import (
    aggregate_collection,
    binding_origin,
    binding_source,
    epoch_collection,
)

ZONE = ZoneInfo("Asia/Kuala_Lumpur")
ALGORITHM = "custom-preview-v1"
RATE_PATTERN = re.compile(r"(?:0|[1-9][0-9]{0,2})(?:\.[0-9]{1,6})?\Z")
FINANCIAL_COLLECTIONS = frozenset(
    {
        "wallets",
        "walletOperations",
        "ledgerTransactions",
        "walletTransactions",
        "financialDecisions",
        "financialAuditEvents",
    }
)


def month_at(value: datetime) -> str:
    return value.astimezone(ZONE).strftime("%Y-%m")


def checked_month(value: str) -> str:
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value):
        raise AppError("INVALID_PERIOD", "Use YYYY-MM.", 422)
    year = int(value[:4])
    if not 1970 <= year <= 9998:
        raise AppError("INVALID_PERIOD", "Year is outside the supported range.", 422)
    return value


def checked_rate(value: object) -> str:
    if not isinstance(value, str) or not RATE_PATTERN.fullmatch(value):
        raise AppError("INVALID_RATE", "Use a positive RM/kWh decimal with up to six places.", 422)
    try:
        rate = Decimal(value)
    except InvalidOperation:
        raise AppError("INVALID_RATE", "Invalid rate.", 422) from None
    if not Decimal("0") < rate <= Decimal("100"):
        raise AppError("INVALID_RATE", "Rate must be above zero and at most RM100.", 422)
    return format(rate, "f")


def effective_rows(tx: UnitOfWork, policy: Record | None) -> list[Record]:
    if not policy:
        return []
    return [ManagementService.required(tx, "rateVersions", key) for key in policy["revision_ids"]]


def current_rate(rows: list[Record], month: str) -> Record | None:
    superseded = {row["supersedes_id"] for row in rows if row["supersedes_id"]}
    candidates = [
        row for row in rows if row["id"] not in superseded and row["effective_month"] <= month
    ]
    return max(
        candidates,
        key=lambda row: (row["effective_month"], row["version"]),
        default=None,
    )


def pending_rate(rows: list[Record], month: str) -> Record | None:
    superseded = {row["supersedes_id"] for row in rows if row["supersedes_id"]}
    candidates = [
        row for row in rows if row["id"] not in superseded and row["effective_month"] > month
    ]
    return min(
        candidates,
        key=lambda row: (row["effective_month"], row["version"]),
        default=None,
    )


def custom_cost(usage: str, rate: str) -> tuple[str, int]:
    """Shared calculation for preview, demo assessment and forecast cost."""
    with localcontext() as ctx:
        ctx.prec = 50
        energy, price = Decimal(usage), Decimal(checked_rate(rate))
        if not energy.is_finite() or not Decimal("0") <= energy <= Decimal("1000000000"):
            raise AppError("INVALID_USAGE", "Validated bounded usage is required.", 422)
        total = energy * price
        return format(total.normalize(), "f"), int(
            (total * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        )


def billable_usage(
    policy: Record | None, chosen: Record, aggregate: Record, month: str, binding: Record | None
) -> tuple[str, Record]:
    initial = bool(chosen.get("effective_from") and chosen["effective_month"] == month)
    if (
        (
            aggregate.get("has_gaps")
            and not aggregate.get("gap_count")
            and not aggregate.get("billing_history_unknown")
        )
        or (aggregate.get("has_unallocated") and aggregate.get("unallocated_count") == 0)
        or (
            not initial
            and (
                aggregate.get("billing_history_unknown")
                or (aggregate.get("has_gaps") and "billable_kwh" not in aggregate)
            )
        )
    ):
        raise AppError(
            "UNRESOLVED_EVIDENCE", "Historical usage evidence cannot be separated safely.", 409
        )
    activation = (policy or {}).get("initial_activation") or {}
    baseline = (activation.get("baseline") or {}) if initial else {}
    if initial and (
        activation.get("rate_version_id") != chosen["id"]
        or not binding
        or baseline.get("binding_id") != binding["id"]
        or baseline.get("aggregate_id") != aggregate["id"]
        or aggregate["revision"] <= baseline.get("aggregate_revision", aggregate["revision"])
    ):
        raise AppError(
            "AWAITING_RATE_BASELINE", "Waiting for usage after the first eligible reading.", 409
        )
    with localcontext() as ctx:
        ctx.prec = 50
        observed = Decimal(aggregate["observed_kwh"]) - Decimal(baseline.get("observed_kwh", "0"))
        usage = Decimal(str(aggregate.get("billable_kwh", aggregate["observed_kwh"]))) - Decimal(
            baseline.get("billable_kwh", "0")
        )
        if not Decimal(0) <= usage <= observed:
            raise AppError("UNRESOLVED_EVIDENCE", "Billing baseline could not be reconciled.", 409)
        gaps = aggregate.get("gap_count", 0) - baseline.get("gap_count", 0)
        crossings = aggregate.get("unallocated_count", 0) - baseline.get("unallocated_count", 0)
        return format(usage, "f"), {
            "excluded_observed_kwh": format(observed - usage, "f"),
            "unallocated_readings": crossings,
            "excluded_gap_readings": gaps,
            "has_unallocated": bool(
                crossings or gaps or (not initial and aggregate.get("has_unallocated"))
            ),
        }


def price_usage(
    chosen: Record, usage: str, month: str, *, close: bool = False
) -> tuple[str, int, dict[str, int], Record | None]:
    if chosen["mode"] == "CUSTOM_FIXED_RATE":
        raw, total = custom_cost(usage, chosen["rate_rm_per_kwh"])
        return raw, total, {"custom_usage_sen": total}, None
    if chosen.get("algorithm_version") != TNB_ALGORITHM:
        raise AppError("TNB_UNVERIFIED", "A verified TNB pricing revision is required.", 409)
    quote = tnb_cost(usage, month, close=close)
    return (
        quote.unrounded_rm,
        quote.amount_sen,
        quote.components,
        {
            "algorithm_version": TNB_ALGORITHM,
            "period": month,
            "protection_kwh": quote.protection_kwh,
            "afa_rate_rm_per_kwh": quote.afa_rate_rm_per_kwh,
            "tariff_effective_from": FIRST_MONTH,
            "tariff_effective_through": LAST_MONTH,
            "base_source": BASE_SOURCE,
            "eei_source": EEI_SOURCE,
            "protection_source": PROTECTION_SOURCE,
            "kwtbb_source": KWTBB_SOURCE,
            "sst_source": SST_SOURCE,
            "afa_source": AFA_NOTICE if quote.afa_rate_rm_per_kwh is not None else None,
            "rounding": "EAzy cumulative HALF_UP whole sen",
        },
    )


class PricingService:
    def __init__(
        self,
        repository: ManagementRepository,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.repository = repository
        self.clock = clock or (lambda: datetime.now(UTC))
        self.management = ManagementService(repository)

    def detail(self, actor: Principal, point_id: str) -> Record:
        today = month_at(self.clock())

        def read(tx: UnitOfWork) -> Record:
            self.management.authorized(tx, actor, "monitoring_point", point_id)
            rows = effective_rows(tx, tx.get("pricingPolicies", point_id))
            active, scheduled = current_rate(rows, today), pending_rate(rows, today)
            return {
                "monitoring_point_id": point_id,
                "version": len(rows),
                "active": active,
                "scheduled": scheduled,
                "history": list(reversed(rows)),
                "non_posting": True,
            }

        return self.repository.run(read)

    def configure(self, actor: Principal, point_id: str, body: Record) -> Record:
        self.management.owner(actor)
        now = self.clock().astimezone(UTC)
        this_month = month_at(now)
        target = checked_month(body["effective_month"])
        if target < this_month:
            raise AppError(
                "INVALID_EFFECTIVE_MONTH",
                "Pricing cannot be backdated.",
                422,
            )
        mode = body["mode"]
        rate = checked_rate(body["rate_rm_per_kwh"]) if mode == "CUSTOM_FIXED_RATE" else None
        if mode == "CUSTOM_FIXED_RATE" and body["rate_rm_per_kwh"] is None:
            raise AppError("INVALID_RATE", "Custom pricing requires a rate.", 422)
        if mode == "TNB_DOMESTIC_GENERAL" and body["rate_rm_per_kwh"] is not None:
            raise AppError("INVALID_RATE", "TNB configuration cannot supply a custom rate.", 422)
        if mode == "TNB_DOMESTIC_GENERAL" and not FIRST_MONTH <= target <= LAST_MONTH:
            raise AppError("TNB_UNVERIFIED", "No verified TNB tariff for that period.", 409)

        def write(tx: UnitOfWork) -> Record:
            point = self.management.authorized(tx, actor, "monitoring_point", point_id)
            prop = tx.get("properties", point["property_id"])
            policy = tx.get("pricingPolicies", point_id)
            prior = effective_rows(tx, policy)
            if len(prior) != body["expected_version"]:
                raise AppError("STALE_VERSION", "Pricing changed. Refresh before editing.", 409)
            if len(prior) >= 48:
                raise AppError("VERSION_LIMIT", "Pricing schedule limit reached.", 409)
            immediate = target == this_month
            if immediate:
                active = current_rate(prior, this_month)
                legacy_tnb = bool(
                    active
                    and mode == "TNB_DOMESTIC_GENERAL"
                    and active["mode"] == mode
                    and active.get("algorithm_version") != TNB_ALGORITHM
                )
                if (
                    not prop
                    or prop.get("schema_version") != 2
                    or (policy or {}).get("initial_activation")
                    or (active and not legacy_tnb)
                    or tx.get("billingPeriods", digest(f"bill:{point['property_id']}:{target}"))
                ):
                    raise AppError(
                        "INVALID_EFFECTIVE_MONTH",
                        "Only the first effective V2 pricing revision may start this month.",
                        422,
                    )
            previous_pending = pending_rate(prior, this_month)
            next_version = len(prior) + 1
            key = digest(f"rate:{point_id}:{next_version}")
            new_rate: Record = {
                "id": key,
                "monitoring_point_id": point_id,
                "mode": mode,
                "effective_month": target,
                "rate_rm_per_kwh": rate,
                "version": next_version,
                "supersedes_id": previous_pending["id"] if previous_pending else None,
                "created_at": now.isoformat(),
                "created_by": actor.uid,
                "algorithm_version": TNB_ALGORITHM if mode == "TNB_DOMESTIC_GENERAL" else ALGORITHM,
                "effective_from": now.isoformat() if immediate else None,
            }
            tx.create("rateVersions", key, new_rate)
            tx.put(
                "pricingPolicies",
                point_id,
                {
                    **(policy or {}),
                    "id": point_id,
                    "monitoring_point_id": point_id,
                    "version": next_version,
                    "revision_ids": [*(policy["revision_ids"] if policy else []), key],
                    "updated_at": now.isoformat(),
                    **(
                        {
                            "initial_activation": {
                                "rate_version_id": key,
                                "month": target,
                                "effective_from": now.isoformat(),
                            }
                        }
                        if immediate
                        else {}
                    ),
                },
            )
            return new_rate

        return run_contended(self.repository, write)

    def preview(self, actor: Principal, point_id: str, period: str | None) -> Record:
        now = self.clock().astimezone(UTC)
        target = checked_month(period or month_at(now))
        first = datetime(int(target[:4]), int(target[5:7]), 1, tzinfo=ZONE)
        start, end, _ = bounds(first, "month")

        def read(tx: UnitOfWork) -> Record:
            # A point read never invokes wallet discovery or billing posting.
            point = self.management.authorized(tx, actor, "monitoring_point", point_id)
            prop = tx.get("properties", point["property_id"])
            binding = (
                tx.get("deviceBindings", point["active_binding_id"])
                if point.get("active_binding_id")
                else None
            )
            source = (
                binding_source(binding)
                if prop and prop.get("schema_version") == 2
                else "LOCAL_SIMULATOR"
            )
            aggregate = tx.get(
                aggregate_collection(source), aggregate_key(point_id, "month", start)
            )
            policy = tx.get("pricingPolicies", point_id)
            chosen = current_rate(effective_rows(tx, policy), target)
            quarantined = tx.find(
                epoch_collection(source),
                {"monitoring_point_id": point_id, "blocked": True},
                limit=1,
            )
            warnings = ["PARTIAL_OBSERVATIONS", "UNVERIFIED_COVERAGE"]
            if aggregate and aggregate["has_unallocated"]:
                warnings.append("UNALLOCATED_ENERGY_EXCLUDED")
            if aggregate and aggregate["has_gaps"]:
                warnings.append("UNRESOLVED_GAP")
            if quarantined:
                warnings.append("QUARANTINED_EPOCH")
            availability = "AVAILABLE"
            if not aggregate or (
                aggregate["delta_count"] == 0 and not aggregate.get("unallocated_count")
            ):
                availability = "NO_MEASURED_DELTA"
            elif quarantined or (
                source == "PZEM_PILOT" and binding_origin(binding) != "SYNTHETIC_TEST"
            ):
                availability = "UNRESOLVED_EVIDENCE"
            elif not chosen:
                availability = "RATE_NOT_EFFECTIVE"
            raw_cost: str | None = None
            rounded_sen: int | None = None
            usage: str | None = None
            components: dict[str, int] | None = None
            evidence: Record | None = None
            coverage: Record | None = None
            if availability == "AVAILABLE" and chosen and aggregate:
                try:
                    usage, coverage = billable_usage(policy, chosen, aggregate, target, binding)
                    if coverage["has_unallocated"]:
                        warnings.append("UNVERIFIED_USAGE_EXCLUDED_FROM_CHARGES")
                    raw_cost, rounded_sen, components, evidence = price_usage(chosen, usage, target)
                except AppError as error:
                    availability = error.code
                    warnings.append(error.code)
            return {
                "monitoring_point_id": point["id"],
                "period_key": target,
                "interval_start": start.isoformat(),
                "interval_end": end.isoformat(),
                "calculation_availability": availability,
                "usage_completeness": "PARTIAL" if aggregate else "UNKNOWN",
                "observed_kwh": aggregate["observed_kwh"] if aggregate else None,
                "unrounded_cost_rm": raw_cost,
                "rounded_preview_sen": rounded_sen,
                "rate_version_id": chosen["id"] if chosen else None,
                "aggregate_id": aggregate["id"] if aggregate else None,
                "aggregate_revision": aggregate["revision"] if aggregate else None,
                "algorithm_version": chosen.get("algorithm_version", ALGORITHM)
                if chosen
                else ALGORITHM,
                "billable_kwh": usage,
                "billing_coverage": coverage,
                "components": components,
                "tariff_evidence": evidence,
                "warnings": warnings,
                "non_posting": True,
                "calculated_at": now.isoformat(),
            }

        return self.repository.run(read)
