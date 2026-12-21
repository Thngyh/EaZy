"""Isolated Demo billing, using the existing pricing, transaction and wallet ledger.

No timers/network/cloud construction at import; no user-supplied kWh or final total.
Real-money eligibility is never enabled. An unverified pilot remains blocked.
"""

import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from eazy.config import Settings
from eazy.domain import Principal, Role
from eazy.management.ports import ManagementRepository, Record, UnitOfWork
from eazy.management.service import ManagementService, digest, fail
from eazy.pricing.service import (
    ZONE,
    billable_usage,
    checked_month,
    current_rate,
    effective_rows,
    month_at,
    price_usage,
)
from eazy.telemetry.aggregation import aggregate_key, bounds
from eazy.telemetry.sources import (
    aggregate_collection,
    binding_origin,
    binding_source,
    epoch_collection,
)
from eazy.wallets.service import WalletService


def period_id(property_id: str, month: str) -> str:
    return digest("bill:" + property_id + ":" + month)


class DemoBilling:
    def __init__(
        self,
        repository: ManagementRepository,
        settings: Settings,
        clock: Callable[[], datetime] | None = None,
    ):
        self.repository, self.settings = repository, settings
        self.clock = clock or (lambda: datetime.now(UTC))
        self.management = ManagementService(repository, clock=self.clock)
        self.wallets = WalletService(repository, settings, self.clock)

    def evaluate(
        self, actor: Principal, property_id: str, month: str | None = None, *, close: bool = False
    ) -> Record:
        self.wallets.guard()
        self.management.owner(actor)
        now = self.clock().astimezone(UTC)
        target = checked_month(month or month_at(now))
        first = datetime(int(target[:4]), int(target[5:]), 1, tzinfo=ZONE)
        start, end, _ = bounds(first, "month")
        if first > now or (close and now < end):
            fail("PERIOD_NOT_DUE", "This billing period is not due.")
        key = period_id(property_id, target)

        def assess(tx: UnitOfWork, timestamp: str) -> Record:
            prop = self.management.property(tx, actor, property_id)
            point = self.management.effective_point(tx, actor, property_id)
            if prop["usage"] != "RENTAL" or prop["billing_mode"] != "PREPAID":
                fail("MONITORING_ONLY", "Monitoring Only never creates electricity charges.")
            previous = tx.get("billingPeriods", key)
            if previous and previous["status"] == "CLOSED":
                if close:
                    return previous
                fail("PERIOD_CLOSED", "This bill is closed; late corrections require review.")
            binding = (
                tx.get("deviceBindings", point["active_binding_id"])
                if point["active_binding_id"]
                else None
            )
            if not binding or binding["status"] != "ACTIVE":
                fail("NO_ACTIVE_METER", "An active authorized measurement source is required.")
            source = binding_source(binding)
            origin = binding_origin(binding)
            if source == "PZEM_PILOT" and origin != "SYNTHETIC_TEST":
                # Only a separately reviewed, operator-trusted measured-demo acceptance
                # may eventually enable this path. No client can toggle eligibility.
                fail(
                    "MEASUREMENT_NOT_ACCEPTED", "Pilot measurement has not passed Demo acceptance."
                )
            epoch = tx.get(epoch_collection(source), binding["energy_epoch"])
            aggregate = tx.get(
                aggregate_collection(source), aggregate_key(point["id"], "month", start)
            )
            policy = tx.get("pricingPolicies", point["id"])
            chosen = current_rate(effective_rows(tx, policy), target)
            if (
                not epoch
                or epoch.get("blocked")
                or not aggregate
                or (not aggregate.get("delta_count") and not aggregate.get("unallocated_count"))
                or aggregate.get("quality") != "PARTIAL"
                or aggregate.get("interval_start") != start.isoformat()
                or aggregate.get("interval_end") != end.isoformat()
            ):
                fail("UNRESOLVED_EVIDENCE", "Valid, allocated measurement evidence is required.")
            checkpoint = tx.get("acceptedReadings", aggregate["last_checkpoint_id"])
            if (
                not checkpoint
                or checkpoint.get("quality") != "ACCEPTED"
                or checkpoint.get("binding_id") != binding["id"]
                or checkpoint.get("energy_epoch") != binding["energy_epoch"]
                or checkpoint.get("provenance") != source
            ):
                fail("UNRESOLVED_EVIDENCE", "Measurement provenance could not be verified.")
            if not chosen:
                fail("RATE_NOT_EFFECTIVE", "No rate is effective for this month.")
            usage, coverage = billable_usage(policy, chosen, aggregate, target, binding)
            _, assessed, components, tariff_evidence = price_usage(
                chosen, usage, target, close=close
            )
            signature = digest(
                f"{key}:{binding['id']}:{chosen['id']}:{aggregate['revision']}:{assessed}:{close}"
            )
            prior_assessment = tx.get("billingAssessments", signature)
            if prior_assessment:
                return self.management.required(tx, "billingPeriods", key)
            if previous and (
                previous["binding_id"] != binding["id"]
                or previous["rate_version_id"] != chosen["id"]
            ):
                fail(
                    "ALLOCATION_POLICY_REQUIRED", "Changed period source/rate needs billing review."
                )
            if assessed > 1_000_000_000:
                fail("AMOUNT_LIMIT", "Demo assessment exceeds the supported limit.")
            wallet = self.wallets.ensure(tx, actor, timestamp, point)
            state: Record = previous or {
                "id": key,
                "property_id": property_id,
                "monitoring_point_id": point["id"],
                "period_key": target,
                "assessed_sen": 0,
                "collected_sen": 0,
                "outstanding_sen": 0,
                "binding_id": binding["id"],
                "rate_version_id": chosen["id"],
                "status": "OPEN",
                "simulated": True,
                "created_at": timestamp,
                "wallet_adjustment_revision": wallet.get("adjustment_revision", 0),
            }
            delta = assessed - state["assessed_sen"]
            outstanding, collected = state["outstanding_sen"], state["collected_sen"]
            entries: list[Record] = []
            wallet_delta = 0
            kind = "electricity_charge"
            if delta < 0:
                if (
                    not close
                    or wallet.get("adjustment_revision", 0) != state["wallet_adjustment_revision"]
                ):
                    fail("CORRECTION_POLICY_REQUIRED", "This correction requires separate review.")
                cancel = min(outstanding, -delta)
                outstanding -= cancel
                refund = -delta - cancel
                if refund > collected:
                    fail("RECONCILIATION_REQUIRED", "Bill evidence does not reconcile.")
                collected -= refund
                wallet_delta = refund
                entries = [
                    {"account": "receivable:" + key, "delta_sen": cancel},
                    {"account": "electricity_usage", "delta_sen": delta},
                ]
                kind = "refund"
            else:
                outstanding += delta
                payment = 0 if close else min(wallet["available_sen"], delta)
                outstanding -= payment
                collected += payment
                wallet_delta = -payment
                entries = [
                    {"account": "receivable:" + key, "delta_sen": payment - delta},
                    {"account": "electricity_usage", "delta_sen": delta},
                ]
                if not delta and payment:
                    kind = "settlement"
            transaction_id = None
            if delta or wallet_delta:
                op: Record = {
                    "id": signature,
                    "operation_type": kind,
                    "requester_uid": actor.uid,
                    "requester_role": actor.role.value,
                    "destination_wallet_id": wallet["id"],
                    "amount_sen": abs(delta) or abs(wallet_delta),
                    "currency": "MYR",
                    "status": "pending",
                    "reason": f"EaZy observed electricity {target}",
                    "created_at": timestamp,
                    "idempotency_key": signature,
                    "request_payload_hash": signature,
                    "simulated": True,
                }
                posted = self.wallets.post(
                    tx, actor, op, [(wallet, wallet_delta)], timestamp, extra_entries=entries
                )
                if posted["status"] != "posted":
                    fail("RECONCILIATION_REQUIRED", "Electricity posting could not be completed.")
                transaction_id = posted["transaction_id"]
                if wallet_delta:
                    tx.create(
                        "billingSettlements",
                        signature,
                        {
                            "id": signature,
                            "bill_id": key,
                            "transaction_id": transaction_id,
                            "amount_sen": -wallet_delta,
                            "origin": "ASSESSMENT",
                            "posted_at": timestamp,
                            "simulated": True,
                        },
                    )
            if assessed != collected + outstanding or min(outstanding, collected) < 0:
                fail("RECONCILIATION_REQUIRED", "Electricity assessment does not reconcile.")
            state = {
                **state,
                "assessed_sen": assessed,
                "collected_sen": collected,
                "outstanding_sen": outstanding,
                "observed_kwh": usage,
                "total_observed_kwh": aggregate["observed_kwh"],
                "billing_coverage": coverage,
                "aggregate_revision": aggregate["revision"],
                "last_assessment_id": signature,
                "components": components,
                "tariff_evidence": tariff_evidence,
                "pricing_start_at": chosen.get("effective_from")
                if chosen["effective_month"] == target
                else None,
                "usage_completeness": "PARTIAL",
                "updated_at": timestamp,
                "status": "CLOSED" if close else "OPEN",
            }
            if close:
                state.update(
                    closed_at=timestamp,
                    due_at=(now + timedelta(days=7)).isoformat() if outstanding else None,
                )
            tx.put("billingPeriods", key, state)
            if close:
                tx.create("billClosures", key, {**state, "id": key})
                from eazy.notifications.events import emit

                emit(
                    tx,
                    "closed-bill:" + key,
                    "OUTSTANDING" if outstanding else "BILL_CLOSED",
                    "Electricity bill has an outstanding amount"
                    if outstanding
                    else "Electricity bill closed",
                    timestamp,
                    property_id=property_id,
                    target="bill:" + key,
                )
            tx.create(
                "billingAssessments",
                signature,
                {
                    "id": signature,
                    "bill_id": key,
                    "assessed_sen": assessed,
                    "delta_sen": delta,
                    "transaction_id": transaction_id,
                    "checkpoint_id": checkpoint["id"],
                    "aggregate_revision": aggregate["revision"],
                    "rate_version_id": chosen["id"],
                    "components": components,
                    "tariff_evidence": tariff_evidence,
                    "observed_kwh": usage,
                    "source": source,
                    "data_origin": origin,
                    "evaluated_at": timestamp,
                    "closed": close,
                    "simulated": True,
                },
            )
            return state

        return self.wallets.run(actor, assess)

    def pay(self, actor: Principal, property_id: str, body: Record) -> Record:
        self.wallets.guard()
        identifiers = sorted(body["bill_ids"])
        if not identifiers or len(set(identifiers)) != len(identifiers) or len(identifiers) > 50:
            fail("INVALID_SELECTION", "Select distinct outstanding bills.", 422)
        total = body["expected_total_sen"]
        if type(total) is not int or not 0 < total <= 1_000_000_000:
            fail("INVALID_AMOUNT", "Invalid selected total.", 422)
        key = digest(json.dumps([actor.uid, property_id, "bill-payment", body["idempotency_key"]]))
        fingerprint = digest(json.dumps([identifiers, total]))

        def settle(tx: UnitOfWork, now: str) -> Record:
            prop = self.management.property(tx, actor, property_id)
            point = self.management.effective_point(tx, actor, property_id)
            if prop["billing_mode"] != "PREPAID" or not point["prepaid_enabled"]:
                fail("MONITORING_ONLY", "This property has no outstanding prepaid bills.")
            previous = tx.get("walletOperations", key)
            if previous:
                if previous["request_payload_hash"] != fingerprint:
                    fail(
                        "IDEMPOTENCY_CONFLICT",
                        "Payment key was already used for another selection.",
                    )
                return previous
            bills = []
            for identifier in identifiers:
                bill = self.management.required(tx, "billingPeriods", identifier)
                if bill["property_id"] != property_id:
                    fail("NOT_FOUND", "Bill was not found.", 404)
                if bill["status"] != "CLOSED" or bill["outstanding_sen"] <= 0:
                    fail("BILL_NOT_PAYABLE", "Refresh the selection; a bill is no longer payable.")
                if bill["assessed_sen"] != bill["collected_sen"] + bill["outstanding_sen"]:
                    fail("RECONCILIATION_REQUIRED", "Bill evidence does not reconcile.")
                bills.append(bill)
            if sum(bill["outstanding_sen"] for bill in bills) != total:
                fail(
                    "BILL_TOTAL_CHANGED", "The selected bill total changed. Refresh before paying."
                )
            wallet = self.wallets.ensure(
                tx, actor, now, point if actor.role == Role.OWNER else None
            )
            op: Record = {
                "id": key,
                "operation_type": "settlement",
                "requester_uid": actor.uid,
                "requester_role": actor.role.value,
                "property_id": property_id,
                "source_wallet_id": wallet["id"],
                "destination_type": "electricity_bill",
                "amount_sen": total,
                "settled_sen": total,
                "bill_ids": identifiers,
                "currency": "MYR",
                "status": "pending",
                "reason": "Outstanding electricity bill payment",
                "idempotency_key": body["idempotency_key"],
                "request_payload_hash": fingerprint,
                "created_at": now,
                "simulated": True,
            }
            posted = self.wallets.post(
                tx,
                actor,
                op,
                [(wallet, -total)],
                now,
                extra_entries=[
                    {"account": "receivable:" + bill["id"], "delta_sen": bill["outstanding_sen"]}
                    for bill in bills
                ],
            )
            if posted["status"] != "posted":
                return posted
            for bill in bills:
                amount = bill["outstanding_sen"]
                tx.put(
                    "billingPeriods",
                    bill["id"],
                    {
                        **bill,
                        "outstanding_sen": 0,
                        "collected_sen": bill["collected_sen"] + amount,
                        "updated_at": now,
                    },
                )
                settlement_id = digest("bill-payment:" + key + ":" + bill["id"])
                tx.create(
                    "billingSettlements",
                    settlement_id,
                    {
                        "id": settlement_id,
                        "bill_id": bill["id"],
                        "transaction_id": key,
                        "amount_sen": amount,
                        "origin": "MANUAL",
                        "payer_uid": actor.uid,
                        "posted_at": now,
                        "simulated": True,
                    },
                )
            return posted

        return self.wallets.run(actor, settle)

    def bills(
        self, actor: Principal, property_id: str, limit: int = 20, cursor: str | None = None
    ) -> Record:
        self.wallets.guard()

        def read(tx: UnitOfWork) -> Record:
            self.management.historical_point(tx, actor, property_id)
            return self.management.page(
                tx.find(
                    "billingPeriods", {"property_id": property_id}, limit=limit + 1, after=cursor
                ),
                limit,
            )

        return self.repository.run(read)

    def bill(self, actor: Principal, property_id: str, identifier: str) -> Record:
        self.wallets.guard()

        def read(tx: UnitOfWork) -> Record:
            self.management.historical_point(tx, actor, property_id)
            value = self.management.required(tx, "billingPeriods", identifier)
            if value["property_id"] != property_id:
                fail("NOT_FOUND", "Bill was not found.", 404)
            rate = self.management.required(tx, "rateVersions", value["rate_version_id"])
            settlements = tx.find("billingSettlements", {"bill_id": identifier}, limit=51)
            visible = [
                row
                for row in settlements[:50]
                if actor.role == Role.OWNER
                or row.get("origin") == "ASSESSMENT"
                or row.get("payer_uid") == actor.uid
            ]
            return {
                **value,
                "applied_pricing": {
                    field: rate[field]
                    for field in ["mode", "rate_rm_per_kwh", "effective_month", "version"]
                },
                "settlements": [
                    {
                        field: row[field]
                        for field in ["amount_sen", "origin", "posted_at", "simulated"]
                    }
                    for row in visible
                ],
                "settlements_incomplete": len(settlements) > 50 or len(visible) != len(settlements),
                "overdue": bool(
                    value.get("due_at")
                    and value["outstanding_sen"] > 0
                    and self.clock() > datetime.fromisoformat(value["due_at"])
                ),
            }

        return self.repository.run(read)
