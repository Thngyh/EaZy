"""Simulation financial domain: authorizations, balances and evidence commit together."""

import hashlib
import json
from collections.abc import Callable
from datetime import UTC, datetime
from uuid import uuid4

from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.management.contention import run_contended
from eazy.management.ports import ManagementRepository, R, Record, UnitOfWork
from eazy.management.service import ManagementService, digest, fail
from eazy.wallets.models import parse_sen


class WalletService:
    def __init__(
        self,
        repository: ManagementRepository,
        settings: Settings,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.repository = repository
        self.settings = settings
        self.management = ManagementService(repository)
        self.clock = clock or (lambda: datetime.now(UTC))

    def guard(self) -> None:
        s = self.settings
        if (
            not s.financial_simulation
            or s.environment not in {"development", "test"}
            or not s.use_emulators
            or not s.project_id.startswith("demo-")
        ):
            fail("SIMULATION_DISABLED", "Financial simulation is not enabled.", 403)

    def admin(self, p: Principal) -> None:
        self.guard()
        allowed = {
            uid.strip() for uid in self.settings.test_verifier_uids.split(",") if uid.strip()
        }
        if p.uid not in allowed:
            fail("FORBIDDEN", "Test verification permission is required.", 403)

    def audit(
        self,
        tx: UnitOfWork,
        key: str,
        p: Principal,
        action: str,
        now: str,
        operation_id: str | None = None,
    ) -> None:
        tx.create(
            "financialAuditEvents",
            key,
            {
                "id": key,
                "actor_uid": p.uid,
                "action": action,
                "operation_id": operation_id,
                "created_at": now,
                "simulated": True,
            },
        )

    def run(self, p: Principal, callback: Callable[[UnitOfWork, str], R]) -> R:
        self.guard()
        now, event = self.clock().isoformat(), uuid4().hex
        try:
            return run_contended(self.repository, lambda tx: callback(tx, now))
        except AppError as error:
            # A rejected posting rolls back; record sanitized denial separately.
            if error.status in {403, 404, 409, 422}:
                code = error.code
                self.repository.run(lambda tx: self.audit(tx, event, p, "DENIED_" + code, now))
            raise

    def home_scope(self, tx: UnitOfWork, p: Principal, point_id: str) -> Record:
        point = self.management.authorized(tx, p, "monitoring_point", point_id)
        if not point["prepaid_enabled"]:
            fail("INELIGIBLE_WALLET", "This Monitoring Point is not prepaid-enabled.")
        return point

    def ensure(self, tx: UnitOfWork, p: Principal, now: str, point: Record | None = None) -> Record:
        key = digest("home:" + point["id"] if point else "personal:" + p.uid)
        wallet = tx.get("wallets", key)
        if wallet:
            return wallet
        wallet = {
            "id": key,
            "wallet_type": "home" if point else "personal",
            "currency": "MYR",
            "available_sen": 0,
            "status": "active",
            "version": 1,
            "created_at": now,
            "updated_at": now,
            "simulated": True,
        }
        if point:
            wallet.update(property_id=point["property_id"], monitoring_point_id=point["id"])
        else:
            wallet["user_uid"] = p.uid
        tx.create("wallets", key, wallet)
        return wallet

    def authorized(self, tx: UnitOfWork, p: Principal, key: str) -> Record:
        wallet = self.management.required(tx, "wallets", key)
        if wallet["wallet_type"] == "personal":
            if wallet["user_uid"] != p.uid:
                fail("NOT_FOUND", "Wallet was not found.", 404)
        else:
            point = self.home_scope(tx, p, wallet["monitoring_point_id"])
            if point["property_id"] != wallet["property_id"]:
                fail("NOT_FOUND", "Wallet was not found.", 404)
        return wallet

    @staticmethod
    def active(wallet: Record) -> None:
        if wallet["status"] != "active":
            fail("INACTIVE_WALLET", "Wallet is not active.")

    def personal(self, p: Principal) -> Record:
        self.guard()
        if p.role != Role.TENANT:
            fail("TENANT_REQUIRED", "Only Tenants have a Personal Wallet.", 403)
        return self.run(p, lambda tx, now: self.ensure(tx, p, now))

    def homes(self, p: Principal, limit: int, cursor: str | None) -> Record:
        def read(tx: UnitOfWork, now: str) -> Record:
            page_limit = limit if p.role == Role.OWNER else min(limit, 2)
            if p.role == Role.OWNER:
                points = tx.find(
                    "monitoringPoints",
                    {"owner_uid": p.uid, "prepaid_enabled": True},
                    limit=page_limit + 1,
                    after=cursor,
                )
                next_cursor = points[page_limit - 1]["id"] if len(points) > page_limit else None
                points = points[:page_limit]
            else:
                # Page tenancies first; at most 50 explicit point grants per tenancy.
                leases = tx.find(
                    "tenancies",
                    {"tenant_uid": p.uid, "status": "ACTIVE"},
                    limit=page_limit + 1,
                    after=cursor,
                )
                next_cursor = leases[page_limit - 1]["id"] if len(leases) > page_limit else None
                points = []
                for lease in leases[:page_limit]:
                    self.management.grant(tx, p, lease["property_id"])
                    for key in lease["monitoring_point_ids"]:
                        point = self.management.authorized(tx, p, "monitoring_point", key)
                        if point["prepaid_enabled"]:
                            points.append(point)
            return {
                "items": [
                    self.ensure(tx, p, now, self.home_scope(tx, p, pt["id"])) for pt in points
                ],
                "next_cursor": next_cursor,
            }

        return self.run(p, read)

    def detail(self, p: Principal, key: str) -> Record:
        return self.run(p, lambda tx, now: self.authorized(tx, p, key))

    def operation(
        self, tx: UnitOfWork, p: Principal, kind: str, body: Record, now: str
    ) -> tuple[Record, bool]:
        if body.get("currency", "MYR") != "MYR":
            fail("INVALID_CURRENCY", "Only MYR is supported.", 422)
        # Scope includes endpoint kind and destination. Hash includes all semantic input.
        scope = kind + ":" + body["destination_wallet_id"]
        key = digest(json.dumps([p.uid, scope, body["idempotency_key"]]))
        canonical = json.dumps(body, sort_keys=True, separators=(",", ":"))
        fingerprint = hashlib.sha256(canonical.encode()).hexdigest()
        previous = tx.get("walletOperations", key)
        if previous:
            if previous["request_payload_hash"] != fingerprint:
                fail("IDEMPOTENCY_CONFLICT", "Key was already used for a different request.")
            return previous, True
        return {
            "id": key,
            "operation_type": kind,
            "requester_uid": p.uid,
            "requester_role": p.role.value,
            "destination_wallet_id": body["destination_wallet_id"],
            "amount_sen": parse_sen(body["amount"], self.settings.max_financial_sen),
            "currency": "MYR",
            "request_payload_hash": fingerprint,
            "idempotency_key": body["idempotency_key"],
            "created_at": now,
            "status": "pending",
            "simulated": True,
            "reason": body.get("reason", ""),
            "direction": body.get("direction", "credit"),
        }, False

    def post(
        self,
        tx: UnitOfWork,
        actor: Principal,
        op: Record,
        changes: list[tuple[Record, int]],
        now: str,
        counter: str | None = None,
        *,
        extra_entries: list[Record] | None = None,
    ) -> Record:
        entries = list(extra_entries or [])
        settled = 0
        allocated = []
        period_updates = []
        settlement_records = []
        for wallet, delta in changes:
            if (
                wallet["wallet_type"] == "home"
                and delta > 0
                and op["operation_type"] in {"topup", "transfer"}
                and (tx.get("properties", wallet["property_id"]) or {}).get("schema_version") == 2
            ):
                periods = tx.find(
                    "billingPeriods", {"property_id": wallet["property_id"]}, limit=51
                )
                debts = [row for row in periods if row["outstanding_sen"] > 0]
                if len(periods) > 50 or len(debts) > 1:
                    fail("ALLOCATION_POLICY_REQUIRED", "Multiple bill allocation needs review.")
                if debts:
                    bill = debts[0]
                    payment = min(delta, bill["outstanding_sen"])
                    period_updates.append(
                        {
                            **bill,
                            "outstanding_sen": bill["outstanding_sen"] - payment,
                            "collected_sen": bill["collected_sen"] + payment,
                            "updated_at": now,
                        }
                    )
                    settlement_records.append(
                        {
                            "id": digest("bill-payment:" + op["id"] + ":" + bill["id"]),
                            "bill_id": bill["id"],
                            "transaction_id": op["id"],
                            "amount_sen": payment,
                            "payer_uid": op["requester_uid"],
                            "origin": "FUNDING",
                            "posted_at": now,
                            "simulated": True,
                        }
                    )
                    entries.append({"account": "receivable:" + bill["id"], "delta_sen": payment})
                    delta -= payment
                    settled += payment
            allocated.append((wallet, delta))
        changes = allocated
        for wallet, delta in changes:
            self.active(wallet)
            new_balance = wallet["available_sen"] + delta
            if new_balance < 0:
                failed = {
                    **op,
                    "status": "failed",
                    "failure_code": "INSUFFICIENT_FUNDS",
                    "completed_at": now,
                }
                tx.put("walletOperations", op["id"], failed)
                self.audit(
                    tx,
                    digest("failed:" + op["id"]),
                    actor,
                    "FAILED_" + op["operation_type"],
                    now,
                    op["id"],
                )
                return failed
            if new_balance > 1_000_000_000:
                fail("BALANCE_LIMIT", "Wallet exceeds the simulation balance limit.")
            entries.append({"account": "wallet:" + wallet["id"], "delta_sen": delta})
        if counter:
            entries.append({"account": counter, "delta_sen": -sum(e["delta_sen"] for e in entries)})
        if sum(e["delta_sen"] for e in entries) != 0:
            fail("UNBALANCED_LEDGER", "Financial entries do not balance.", 500)
        for period in period_updates:
            tx.put("billingPeriods", period["id"], period)
        for record in settlement_records:
            tx.create("billingSettlements", record["id"], record)
        transaction_id = op["id"]
        ledger = {
            "id": transaction_id,
            "operation_id": op["id"],
            "receipt_id": transaction_id,
            "transaction_type": op["operation_type"],
            "amount_sen": op["amount_sen"],
            "currency": "MYR",
            "simulated": True,
            "status": "posted",
            "posted_at": now,
            "initiator_uid": op["requester_uid"],
            "posting_actor_uid": actor.uid,
            "entries": entries,
            "wallet_ids": [w["id"] for w, _ in changes],
            "reason": op["reason"],
            "settled_sen": settled,
            "property_id": next(
                (w.get("property_id") for w, _ in changes if w["wallet_type"] == "home"), None
            ),
            "source_type": next((w["wallet_type"] for w, delta in changes if delta < 0), counter),
            "destination_type": next(
                (w["wallet_type"] for w, delta in changes if delta > 0), counter
            ),
        }
        tx.create("ledgerTransactions", transaction_id, ledger)
        for wallet, delta in changes:
            tx.put(
                "wallets",
                wallet["id"],
                {
                    **wallet,
                    "available_sen": wallet["available_sen"] + delta,
                    "version": wallet["version"] + 1,
                    "updated_at": now,
                    "adjustment_revision": wallet.get("adjustment_revision", 0)
                    + int(op["operation_type"] == "adjustment"),
                },
            )
            if (
                wallet["wallet_type"] == "home"
                and (tx.get("properties", wallet["property_id"]) or {}).get("schema_version") == 2
            ):
                from eazy.notifications.credit import observe_credit

                observe_credit(
                    tx,
                    {
                        **wallet,
                        "available_sen": wallet["available_sen"] + delta,
                        "version": wallet["version"] + 1,
                    },
                    now,
                )
            # Projection exposes no other contributor UID, Personal ID or balance.
            tx.create(
                "walletTransactions",
                digest(wallet["id"] + ":" + transaction_id),
                {
                    **self.public_transaction(ledger),
                    "id": digest(wallet["id"] + ":" + transaction_id),
                    "wallet_id": wallet["id"],
                    "delta_sen": delta,
                },
            )
        op = {
            **op,
            "status": "posted",
            "completed_at": now,
            "transaction_id": transaction_id,
            "receipt_id": transaction_id,
        }
        tx.put("walletOperations", op["id"], op)
        self.audit(
            tx, digest("posted:" + op["id"]), actor, "POSTED_" + op["operation_type"], now, op["id"]
        )
        from eazy.notifications.events import emit

        if op["operation_type"] == "topup":
            emit(
                tx,
                "topup:" + op["id"],
                "TOPUP",
                "Demo payment completed",
                now,
                recipient_uid=op["requester_uid"],
                target="receipt:" + transaction_id,
            )
        elif ledger["property_id"] and op["operation_type"] != "transfer":
            emit(
                tx,
                "financial:" + op["id"],
                op["operation_type"].upper(),
                "Home Wallet " + op["operation_type"].replace("_", " "),
                now,
                property_id=ledger["property_id"],
                target="wallet",
            )
        return op

    @staticmethod
    def public_transaction(ledger: Record) -> Record:
        return {
            "transaction_id": ledger["id"],
            "receipt_id": ledger["receipt_id"],
            "transaction_type": ledger["transaction_type"],
            "amount_sen": ledger["amount_sen"],
            "currency": "MYR",
            "simulated": True,
            "status": "posted",
            "posted_at": ledger["posted_at"],
            "reason": ledger["reason"],
            "settled_sen": ledger.get("settled_sen", 0),
            "source_type": ledger["source_type"],
            "destination_type": ledger["destination_type"],
        }

    def transfer(self, p: Principal, body: Record) -> Record:
        self.guard()
        if p.role != Role.TENANT:
            fail("TENANT_REQUIRED", "Only Tenants can transfer Personal Wallet credit.", 403)

        def apply(tx: UnitOfWork, now: str) -> Record:
            destination = self.authorized(tx, p, body["destination_wallet_id"])
            if destination["wallet_type"] != "home":
                fail("INELIGIBLE_WALLET", "Transfers require a Home Wallet.")
            source = self.ensure(tx, p, now)
            op, replay = self.operation(tx, p, "transfer", body, now)
            if replay:
                return op
            op["source_wallet_id"] = source["id"]
            return self.post(
                tx, p, op, [(source, -op["amount_sen"]), (destination, op["amount_sen"])], now
            )

        return self.financial_result(self.run(p, apply))

    @staticmethod
    def financial_result(op: Record) -> Record:
        if op["status"] == "failed":
            fail(op["failure_code"], "Financial request was declined.")
        return op

    def topup(self, p: Principal, body: Record) -> Record:
        def apply(tx: UnitOfWork, now: str) -> Record:
            wallet = self.authorized(tx, p, body["destination_wallet_id"])
            self.active(wallet)
            if wallet["wallet_type"] == "personal" and p.role != Role.TENANT:
                fail("TENANT_REQUIRED", "Legacy Owner Personal Wallets are read-only.", 403)
            op, replay = self.operation(tx, p, "topup", body, now)
            if replay:
                return op
            tx.create("walletOperations", op["id"], op)
            self.audit(tx, digest("requested:" + op["id"]), p, "TOPUP_REQUESTED", now, op["id"])
            return op

        return self.run(p, apply)

    def adjustment(self, p: Principal, key: str, body: Record) -> Record:
        self.guard()
        if (
            not isinstance(body.get("reason"), str)
            or not body["reason"].strip()
            or len(body["reason"]) > 120
            or body.get("direction") not in {"credit", "debit"}
        ):
            fail("INVALID_REQUEST", "A direction and nonblank adjustment reason are required.", 422)
        if p.role != Role.OWNER:
            fail("FORBIDDEN", "Owner permission is required.", 403)
        age = int(self.clock().timestamp()) - p.auth_time if type(p.auth_time) is int else -1
        if not 0 <= age <= self.settings.recent_auth_seconds:
            fail("RECENT_AUTH_REQUIRED", "Re-authenticate before adjusting a Home Wallet.", 403)

        def apply(tx: UnitOfWork, now: str) -> Record:
            wallet = self.authorized(tx, p, key)
            if wallet["wallet_type"] != "home":
                fail("FORBIDDEN", "Only Home Wallets support Owner adjustments.", 403)
            prop = self.management.property(tx, p, wallet["property_id"])
            periods = (
                tx.find("billingPeriods", {"property_id": wallet["property_id"]}, limit=51)
                if prop.get("schema_version") == 2
                else []
            )
            if len(periods) > 50 or any(row["outstanding_sen"] for row in periods):
                fail(
                    "ADJUSTMENT_POLICY_REQUIRED", "Adjustment with outstanding bills needs review."
                )
            op, replay = self.operation(
                tx, p, "adjustment", {**body, "destination_wallet_id": key}, now
            )
            if replay:
                return op
            delta = op["amount_sen"] * (-1 if body["direction"] == "debit" else 1)
            return self.post(tx, p, op, [(wallet, delta)], now, "mock_adjustment")

        return self.financial_result(self.run(p, apply))

    def requests(self, p: Principal, limit: int, cursor: str | None, admin: bool = False) -> Record:
        if admin:
            self.admin(p)

        def read(tx: UnitOfWork, now: str) -> Record:
            filters = {"operation_type": "topup"}
            filters.update({"status": "pending"} if admin else {"requester_uid": p.uid})
            values = tx.find("walletOperations", filters, limit=limit + 1, after=cursor)
            return self.management.page(values, limit)

        return self.run(p, read)

    def decide(
        self,
        p: Principal,
        key: str,
        approve: bool,
        body: Record,
        resolve_role: Callable[[str], Role | None],
    ) -> Record:
        self.admin(p)
        initial = self.repository.run(
            lambda tx: self.management.required(tx, "walletOperations", key)
        )
        role = resolve_role(initial["requester_uid"])  # External Auth call outside retry callback.

        def apply(tx: UnitOfWork, now: str) -> Record:
            op = self.management.required(tx, "walletOperations", key)
            if op["operation_type"] != "topup":
                fail("NOT_FOUND", "Top-up request was not found.", 404)
            if op["requester_uid"] == p.uid:
                fail(
                    "SELF_APPROVAL_FORBIDDEN", "A separate verifier must decide this request.", 403
                )
            decision_id = digest(json.dumps([p.uid, key, body["idempotency_key"]]))
            payload_hash = digest(json.dumps([approve, body.get("reason", "")]))
            previous = tx.get("financialDecisions", decision_id)
            if previous and previous["payload_hash"] != payload_hash:
                fail("IDEMPOTENCY_CONFLICT", "Decision key has a different payload.")
            if op["status"] != "pending":
                if previous:
                    return op
                if (approve and op["status"] == "posted") or (
                    not approve and op["status"] == "rejected"
                ):
                    return op
                fail("OPERATION_FINAL", "This request already has a final decision.")
            op = {
                **op,
                "verification_actor_uid": p.uid,
                "verified_at": now,
                "verification_reason": body.get("reason", ""),
            }
            tx.create(
                "financialDecisions", decision_id, {"id": decision_id, "payload_hash": payload_hash}
            )
            self.audit(
                tx,
                digest("decision:" + key),
                p,
                "TOPUP_APPROVED" if approve else "TOPUP_REJECTED",
                now,
                key,
            )
            if not approve:
                op.update(status="rejected", completed_at=now)
                tx.put("walletOperations", key, op)
                return op
            try:
                if role is None or role.value != op["requester_role"]:
                    fail("ACCESS_REVOKED", "Requester is no longer eligible.", 403)
                requester = Principal(op["requester_uid"], role)
                wallet = self.authorized(tx, requester, op["destination_wallet_id"])
                if wallet["wallet_type"] == "personal" and requester.role != Role.TENANT:
                    fail("ACCESS_REVOKED", "Legacy Owner Personal Wallet is read-only.", 403)
                self.active(wallet)
            except AppError as error:
                if error.status not in {403, 404, 409}:
                    raise
                op.update(status="failed", completed_at=now, failure_code="ACCESS_REVOKED")
                tx.put("walletOperations", key, op)
                self.audit(tx, digest("failed:" + key), p, "TOPUP_ACCESS_REVOKED", now, key)
                return op
            return self.post(tx, p, op, [(wallet, op["amount_sen"])], now, "mock_clearing")

        return self.run(p, apply)

    def historical_wallet(self, tx: UnitOfWork, p: Principal, key: str) -> Record:
        wallet = self.management.required(tx, "wallets", key)
        if p.role == Role.OWNER and wallet["wallet_type"] == "home":
            prop = self.management.required(tx, "properties", wallet["property_id"])
            if prop["owner_uid"] == p.uid and prop.get("lifecycle") == "REMOVED":
                point = self.management.required(
                    tx, "monitoringPoints", wallet["monitoring_point_id"]
                )
                if (
                    point["property_id"] == prop["id"]
                    and prop.get("monitoring_point_id") == point["id"]
                ):
                    return wallet
        return self.authorized(tx, p, key)

    def history(self, p: Principal, key: str, limit: int, cursor: str | None) -> Record:
        def read(tx: UnitOfWork, now: str) -> Record:
            wallet = self.historical_wallet(tx, p, key)
            position = None
            if cursor:
                anchor = tx.get("walletTransactions", cursor)
                if not anchor or anchor["wallet_id"] != key:
                    fail("INVALID_CURSOR", "History cursor is not valid for this wallet.", 422)
                position = (anchor["posted_at"], cursor)
            values = tx.wallet_history(key, limit=limit + 1, after=position)
            page = self.management.page(values, limit)
            if p.role == Role.TENANT and wallet["wallet_type"] == "home":
                # Page the underlying rows first, retaining the cursor even when privacy hides rows.
                page["items"] = [
                    row
                    for row in page["items"]
                    if self.tenant_history_visible(
                        p, self.management.required(tx, "ledgerTransactions", row["transaction_id"])
                    )
                ]
                page["privacy_filtered"] = True
            page["items"] = [
                {k: v for k, v in row.items() if k != "initiator_uid"} for row in page["items"]
            ]
            return page

        return self.run(p, read)

    @staticmethod
    def tenant_history_visible(p: Principal, row: Record) -> bool:
        return row.get("initiator_uid") == p.uid or row["transaction_type"] in {
            "electricity_charge",
            "settlement",
            "refund",
            "adjustment",
        }

    def receipt(self, p: Principal, key: str) -> Record:
        def read(tx: UnitOfWork, now: str) -> Record:
            ledger = self.management.required(tx, "ledgerTransactions", key)
            visible = False
            for wallet_id in ledger["wallet_ids"]:
                try:
                    self.historical_wallet(tx, p, wallet_id)
                    visible = True
                except AppError as error:
                    if error.status not in {403, 404, 409}:
                        raise
            if not visible or (
                p.role == Role.TENANT and not self.tenant_history_visible(p, ledger)
            ):
                fail("NOT_FOUND", "Receipt was not found.", 404)
            return self.public_transaction(ledger)

        return self.run(p, read)
