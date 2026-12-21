"""Stage 2 business rules. All authorization and related writes share a transaction."""

import hashlib
import json
import secrets
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any, NoReturn
from uuid import uuid4

from eazy.domain import AppError, Principal, Role
from eazy.management.contention import run_contended
from eazy.management.ports import ManagementRepository, Record, UnitOfWork

COLLECTIONS = {
    "property": "properties",
    "unit": "units",
    "monitoring_point": "monitoringPoints",
    "device": "devices",
    "tenancy": "tenancies",
    "join_request": "joinRequests",
}


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def membership_key(property_id: str, uid: str) -> str:
    return digest(property_id + ":" + uid)


def fail(code: str, message: str, status: int = 409) -> NoReturn:
    raise AppError(code, message, status)


class ManagementService:
    def __init__(
        self,
        repository: ManagementRepository,
        request_id: str = "local-operator",
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.repository = repository
        self.request_id = request_id
        self.clock = clock or (lambda: datetime.now(UTC))

    @staticmethod
    def owner(p: Principal) -> None:
        if p.role != Role.OWNER:
            fail("FORBIDDEN", "Owner permission is required.", 403)

    @staticmethod
    def required(tx: UnitOfWork, collection: str, key: str) -> Record:
        value = tx.get(collection, key)
        if value is None:
            raise AppError("NOT_FOUND", "Resource was not found.", 404)
        return value

    def grant(self, tx: UnitOfWork, p: Principal, property_id: str) -> Record:
        guard = tx.get("tenancyAccess", membership_key(property_id, p.uid))
        tenancy = (
            tx.get("tenancies", guard["active_tenancy_id"])
            if guard and guard.get("active_tenancy_id")
            else None
        )
        if (
            not tenancy
            or tenancy["status"] != "ACTIVE"
            or tenancy["tenant_uid"] != p.uid
            or tenancy["property_id"] != property_id
        ):
            raise AppError("NOT_FOUND", "Resource was not found in your active scope.", 404)
        return tenancy

    def property(self, tx: UnitOfWork, p: Principal, key: str) -> Record:
        value = self.required(tx, "properties", key)
        if value.get("lifecycle", "ACTIVE") != "ACTIVE":
            fail("NOT_FOUND", "Property is no longer available.", 404)
        if p.role == Role.OWNER:
            if value["owner_uid"] != p.uid:
                fail("NOT_FOUND", "Resource was not found.", 404)
        else:
            grant = self.grant(tx, p, key)
            if grant["owner_uid"] != value["owner_uid"]:
                fail("NOT_FOUND", "Resource was not found.", 404)
        return value

    def effective_point(self, tx: UnitOfWork, p: Principal, key: str) -> Record:
        prop = self.property(tx, p, key)
        point_id = prop.get("monitoring_point_id")
        if prop.get("schema_version") != 2 or not point_id:
            fail("LEGACY_REVIEW_REQUIRED", "This property's existing scopes need review.")
        points = tx.find("monitoringPoints", {"property_id": key}, limit=2)
        if len(points) != 1 or points[0]["id"] != point_id:
            fail("SCOPE_INTEGRITY", "Property monitoring configuration needs review.")
        return self.authorized(tx, p, "monitoring_point", point_id)

    def historical_point(self, tx: UnitOfWork, p: Principal, key: str) -> Record:
        prop = self.required(tx, "properties", key)
        if (
            p.role == Role.OWNER
            and prop["owner_uid"] == p.uid
            and prop.get("lifecycle") == "REMOVED"
            and prop.get("schema_version") == 2
        ):
            point = self.required(tx, "monitoringPoints", prop["monitoring_point_id"])
            if point["property_id"] == key and point["owner_uid"] == p.uid:
                return point
        return self.effective_point(tx, p, key)

    def reject_legacy_creation(self, p: Principal, key: str) -> Record:
        self.owner(p)
        self.repository.run(lambda tx: self.property(tx, p, key))
        fail("PROPERTY_ONLY", "Rooms and additional monitoring points cannot be created.")

    def authorized(self, tx: UnitOfWork, p: Principal, kind: str, key: str) -> Record:
        if kind not in COLLECTIONS:
            raise AppError("NOT_FOUND", "Resource was not found.", 404)
        if kind == "property":
            return self.property(tx, p, key)
        value = self.required(tx, COLLECTIONS[kind], key)
        if kind == "join_request" and p.role == Role.TENANT:
            if value["tenant_uid"] != p.uid:
                fail("NOT_FOUND", "Request was not found.", 404)
            return value  # Minimal own-request evidence is not property access.
        if kind == "device":
            if p.role == Role.OWNER:
                if value["owner_uid"] != p.uid:
                    fail("NOT_FOUND", "Device was not found.", 404)
            else:
                if not value["active_binding_id"]:
                    fail("NOT_FOUND", "Device was not found in your active scope.", 404)
                binding = self.required(tx, "deviceBindings", value["active_binding_id"])
                self.authorized(tx, p, "monitoring_point", binding["monitoring_point_id"])
                if binding["status"] != "ACTIVE" or binding["device_id"] != key:
                    fail("NOT_FOUND", "Device was not found.", 404)
            return value
        prop = self.property(tx, p, value["property_id"])
        if value["owner_uid"] != prop["owner_uid"]:
            fail("NOT_FOUND", "Resource was not found.", 404)
        if prop.get("schema_version") == 2 and kind == "monitoring_point":
            if prop.get("monitoring_point_id") != key:
                fail("NOT_FOUND", "Resource was not found.", 404)
            if value.get("prepaid_enabled") != (prop["billing_mode"] == "PREPAID"):
                fail("SCOPE_INTEGRITY", "Property billing configuration needs review.")
        if p.role == Role.TENANT:
            grant = self.grant(tx, p, prop["id"])
            if kind == "unit" and key not in grant["unit_ids"]:
                fail("NOT_FOUND", "Unit was not found in your active scope.", 404)
            if kind == "monitoring_point" and key not in grant["monitoring_point_ids"]:
                fail("NOT_FOUND", "Point was not found in your active scope.", 404)
            if kind == "tenancy" and (value["tenant_uid"] != p.uid or value["status"] != "ACTIVE"):
                fail("NOT_FOUND", "Active tenancy was not found.", 404)
        return value

    def run(
        self, p: Principal, action: str | None, operation: Callable[[UnitOfWork, str, str], Record]
    ) -> Record:
        now, op_id = self.clock().isoformat(), uuid4().hex

        def apply(tx: UnitOfWork) -> Record:
            user = tx.get("users", digest(p.uid)) if action else None
            result = operation(tx, now, op_id)
            if action:
                if not user or user["role"] != p.role.value:
                    tx.put(
                        "users",
                        digest(p.uid),
                        {
                            "uid": p.uid,
                            "role": p.role.value,
                            "created_at": user["created_at"] if user else now,
                            "updated_at": now,
                            "source": "FIREBASE_AUTH_REFERENCE",
                        },
                    )
                tx.put(
                    "auditEvents",
                    op_id,
                    {
                        "id": op_id,
                        "actor_uid": p.uid,
                        "actor_role": p.role.value,
                        "action": action,
                        "target_id": result.get("id"),
                        "property_id": result.get(
                            "property_id",
                            result.get("id") if action.startswith("PROPERTY") else None,
                        ),
                        "request_id": self.request_id,
                        "created_at": now,
                    },
                )
            return result

        return (
            run_contended(self.repository, apply)
            if action in {"DEVICE_ASSIGNMENT_CHANGED", "JOIN_DECISION", "PROPERTY_EDITED"}
            else self.repository.run(apply)
        )

    @staticmethod
    def entity(
        p: Principal, key: str, now: str, fields: Record, *, owner_uid: str | None = None
    ) -> Record:
        return {
            **fields,
            "id": key,
            "owner_uid": owner_uid or p.uid,
            "version": 1,
            "created_at": now,
            "updated_at": now,
        }

    @staticmethod
    def page(values: list[Record], limit: int) -> Record:
        return {
            "items": values[:limit],
            "next_cursor": values[limit - 1]["id"] if len(values) > limit else None,
        }

    def read(self, p: Principal, kind: str, key: str) -> Record:
        return self.run(p, None, lambda tx, now, op: self.authorized(tx, p, kind, key))

    def list_properties(self, p: Principal, limit: int, after: str | None) -> Record:
        def get(tx: UnitOfWork, now: str, op: str) -> Record:
            if p.role == Role.OWNER:
                page = self.page(
                    tx.find("properties", {"owner_uid": p.uid}, limit=limit + 1, after=after), limit
                )
                page["items"] = [
                    row for row in page["items"] if row.get("lifecycle", "ACTIVE") == "ACTIVE"
                ]
                return page
            leases = tx.find(
                "tenancies", {"tenant_uid": p.uid, "status": "ACTIVE"}, limit=limit + 1, after=after
            )
            values = [self.property(tx, p, lease["property_id"]) for lease in leases[:limit]]
            return {
                "items": values,
                "next_cursor": leases[limit - 1]["id"] if len(leases) > limit else None,
            }

        return self.run(p, None, get)

    def create_property(self, p: Principal, fields: Record) -> Record:
        self.owner(p)
        if "usage" in fields:
            return self.create_v2_property(p, fields)
        if not fields.keys() <= {"name", "address", "description"}:
            fail("INVALID_REQUEST", "Fields cannot be created.", 422)

        def create(tx: UnitOfWork, now: str, key: str) -> Record:
            value = self.entity(p, key, now, {**fields, "timezone": "Asia/Kuala_Lumpur"})
            tx.put("properties", key, value)
            return value

        return self.run(p, "PROPERTY_CREATED", create)

    def create_v2_property(self, p: Principal, fields: Record) -> Record:
        """One request, Property and internal point; never provision wallets on create.

        Legacy construction remains available only to trusted import/test setup.
        The public creation route requires the V2 contract and an idempotency key.
        """
        allowed = {"name", "address", "description", "usage", "billing_mode", "idempotency_key"}
        if not fields.keys() <= allowed or not fields.get("name", "").strip():
            fail("INVALID_REQUEST", "Invalid property details.", 422)
        usage, mode, token = (
            fields.get("usage"),
            fields.get("billing_mode"),
            fields.get("idempotency_key"),
        )
        if usage not in {"SELF_USE", "RENTAL"} or mode not in {"MONITORING_ONLY", "PREPAID"}:
            fail("INVALID_MODE", "Choose valid property and billing modes.", 422)
        if usage == "SELF_USE" and mode != "MONITORING_ONLY":
            fail("INVALID_MODE", "Self-use supports Monitoring Only.", 422)
        if not isinstance(token, str) or not 16 <= len(token) <= 128:
            fail("IDEMPOTENCY_REQUIRED", "A property request key is required.", 422)
        key = digest(f"v2-property:{p.uid}:{token}")
        point_id = digest("v2-point:" + key)
        payload = digest(json.dumps(fields, sort_keys=True, separators=(",", ":")))
        now = self.clock().isoformat()

        def create(tx: UnitOfWork) -> Record:
            previous = tx.get("propertyRequests", key)
            if previous:
                if previous["payload_hash"] != payload:
                    fail("IDEMPOTENCY_CONFLICT", "Request key was used with different details.")
                return self.property(tx, p, key)
            value = self.entity(
                p,
                key,
                now,
                {
                    "name": fields["name"],
                    "address": fields.get("address", ""),
                    "description": fields.get("description", ""),
                    "timezone": "Asia/Kuala_Lumpur",
                    "schema_version": 2,
                    "usage": usage,
                    "billing_mode": mode,
                    "monitoring_point_id": point_id,
                    "lifecycle": "ACTIVE",
                },
            )
            point = self.entity(
                p,
                point_id,
                now,
                {
                    "property_id": key,
                    "name": fields["name"],
                    "description": "",
                    "unit_id": None,
                    "prepaid_enabled": mode == "PREPAID",
                    "active_binding_id": None,
                    "coverage_status": "UNVERIFIED",
                    "system_managed": True,
                },
            )
            tx.create("properties", key, value)
            tx.create("monitoringPoints", point_id, point)
            tx.create("propertyRequests", key, {"id": key, "payload_hash": payload})
            tx.create(
                "auditEvents",
                digest("property-created:" + key),
                {
                    "id": digest("property-created:" + key),
                    "property_id": key,
                    "target_id": key,
                    "actor_uid": p.uid,
                    "action": "PROPERTY_CREATED",
                    "created_at": now,
                    "request_id": self.request_id,
                },
            )
            return value

        return self.repository.run(create)

    def property_deletion_status(self, p: Principal, key: str) -> Record:
        """Read-only review. Retention/erasure is unapproved (OI-18), never a delete.

        Absence of a Home Wallet is not proof of absence of historical financial
        evidence. Incomplete lifecycle evidence must never permit destruction.
        """
        self.owner(p)
        if self.repository.run(lambda tx: self.property(tx, p, key)).get("schema_version") == 2:
            return self.repository.run(lambda tx: self.removal_review(tx, p, key))

        def inspect(tx: UnitOfWork, now: str, op: str) -> Record:
            prop = self.property(tx, p, key)
            related = {
                label: bool(tx.find(collection, {"property_id": key}, limit=1))
                for label, collection in {
                    "rooms": "units",
                    "monitoring_points": "monitoringPoints",
                    "device_binding_history": "deviceBindings",
                    "tenancy_history": "tenancies",
                    "join_requests": "joinRequests",
                    "invitations": "joinCodes",
                    "wallet_links": "wallets",
                    "audit_history": "auditEvents",
                }.items()
            }
            related["active_tenants"] = bool(
                tx.find("tenancies", {"property_id": key, "status": "ACTIVE"}, limit=1)
            )
            return {
                "property_id": key,
                "property_version": prop["version"],
                "can_delete": False,
                "code": "DELETION_POLICY_REQUIRED",
                "message": (
                    "Property deletion is unavailable. A retention and deletion policy "
                    "must first be approved for property, tenant, device, financial and "
                    "audit history. Nothing has been deleted."
                ),
                "dependencies": related,
                "financial_records": True if related["wallet_links"] else None,
            }

        return self.run(p, None, inspect)

    def list_archived_properties(
        self, p: Principal, limit: int, after: str | None, *, include_financial: bool = True
    ) -> Record:
        self.owner(p)

        def read(tx: UnitOfWork) -> Record:
            page = self.page(
                tx.find(
                    "properties",
                    {"owner_uid": p.uid, "lifecycle": "REMOVED"},
                    limit=limit + 1,
                    after=after,
                ),
                limit,
            )
            items = []
            for prop in page["items"]:
                point = self.historical_point(tx, p, prop["id"])
                wallet = (
                    tx.get("wallets", digest("home:" + point["id"])) if include_financial else None
                )
                if wallet and (
                    wallet.get("property_id") != prop["id"]
                    or wallet.get("monitoring_point_id") != point["id"]
                    or wallet.get("wallet_type") != "home"
                    or type(wallet.get("available_sen")) is not int
                    or wallet["available_sen"] < 0
                ):
                    fail("SCOPE_INTEGRITY", "Archived wallet requires review.")
                items.append(
                    {
                        **prop,
                        "home_wallet_id": wallet["id"] if wallet else None,
                        "retained_balance_sen": wallet["available_sen"] if wallet else None,
                    }
                )
            return {**page, "items": items}

        return self.repository.run(read)

    def relation(self, tx: UnitOfWork, collection: str, key: str | None, property_id: str) -> None:
        if key:
            item = tx.get(collection, key)
            prop = self.required(tx, "properties", property_id)
            if (
                not item
                or item["property_id"] != property_id
                or item["owner_uid"] != prop["owner_uid"]
            ):
                fail("INVALID_RELATION", "Related resource must belong to this property.", 422)

    def create_child(self, p: Principal, property_id: str, kind: str, fields: Record) -> Record:
        self.owner(p)
        allowed = {"name", "description"}
        if kind == "monitoring_point":
            allowed |= {"unit_id", "prepaid_enabled"}
        if kind not in {"unit", "monitoring_point"} or not fields.keys() <= allowed:
            fail("INVALID_REQUEST", "Fields cannot be created.", 422)

        def create(tx: UnitOfWork, now: str, key: str) -> Record:
            prop = self.property(tx, p, property_id)
            if prop.get("schema_version") == 2:
                fail("PROPERTY_ONLY", "Property monitoring is managed automatically.")
            if kind == "monitoring_point":
                self.relation(tx, "units", fields.get("unit_id"), property_id)
                fields_extra = {"coverage_status": "UNVERIFIED", "active_binding_id": None}
            else:
                fields_extra = {}
            value = self.entity(p, key, now, {"property_id": property_id, **fields, **fields_extra})
            tx.put(COLLECTIONS[kind], key, value)
            return value

        return self.run(p, kind.upper() + "_CREATED", create)

    @staticmethod
    def version(value: Record, expected: int) -> None:
        if value["version"] != expected:
            fail("STALE_VERSION", "This record changed. Refresh before saving.")

    def edit(self, p: Principal, kind: str, key: str, fields: Record, expected: int) -> Record:
        self.owner(p)
        allowed = {
            "property": {"name", "address", "description", "usage", "billing_mode"},
            "unit": {"name", "description"},
            "monitoring_point": {"name", "description", "unit_id", "prepaid_enabled"},
            "device": {"name"},
        }
        if kind not in allowed or not fields.keys() <= allowed[kind]:
            fail("INVALID_REQUEST", "Fields cannot be edited.", 422)

        def change(tx: UnitOfWork, now: str, op: str) -> Record:
            value = self.authorized(tx, p, kind, key)
            self.version(value, expected)
            if kind == "monitoring_point" and value.get("system_managed"):
                fail("PROPERTY_ONLY", "Edit the Property settings instead.")
            if kind == "property" and ({"usage", "billing_mode"} & fields.keys()):
                if value.get("schema_version") != 2:
                    fail("LEGACY_REVIEW_REQUIRED", "Existing scopes need review before conversion.")
                usage = fields.get("usage", value["usage"])
                mode = fields.get("billing_mode", value["billing_mode"])
                if usage not in {"SELF_USE", "RENTAL"} or mode not in {
                    "MONITORING_ONLY",
                    "PREPAID",
                }:
                    fail("INVALID_MODE", "Choose valid property and billing modes.", 422)
                if usage == "SELF_USE" and mode != "MONITORING_ONLY":
                    fail("INVALID_MODE", "Self-use supports Monitoring Only.", 422)
                if usage != value["usage"] or mode != value["billing_mode"]:
                    self.conversion_clearance(tx, value)
                    point = self.required(tx, "monitoringPoints", value["monitoring_point_id"])
                    tx.put(
                        "monitoringPoints",
                        point["id"],
                        {
                            **point,
                            "prepaid_enabled": mode == "PREPAID",
                            "version": point["version"] + 1,
                            "updated_at": now,
                        },
                    )
            if kind == "monitoring_point" and "unit_id" in fields:
                self.relation(tx, "units", fields["unit_id"], value["property_id"])
            if kind == "monitoring_point" and fields.get("prepaid_enabled") is False:
                wallet = tx.get("wallets", digest("home:" + key))
                if wallet and wallet["available_sen"]:
                    fail("FUNDED_WALLET", "Settle the funded Home Wallet before disabling prepaid.")
            updated = {**value, **fields, "version": value["version"] + 1, "updated_at": now}
            tx.put(COLLECTIONS[kind], key, updated)
            return updated

        return self.run(p, kind.upper() + "_EDITED", change)

    def conversion_clearance(self, tx: UnitOfWork, prop: Record) -> None:
        if tx.find("tenancies", {"property_id": prop["id"], "status": "ACTIVE"}, limit=1):
            fail("ACTIVE_TENANTS", "Remove active tenants before changing modes.")
        point = self.required(tx, "monitoringPoints", prop["monitoring_point_id"])
        if point["active_binding_id"] or tx.find(
            "deviceBindings", {"property_id": prop["id"], "status": "ACTIVE"}, limit=1
        ):
            fail("ACTIVE_METER", "Disconnect the meter before changing modes.")
        wallet_id = digest("home:" + point["id"])
        wallet = tx.get("wallets", wallet_id)
        historical = tx.find("ledgerTransactions", {"wallet_ids": [wallet_id]}, limit=1)
        if (historical and wallet is None) or (
            wallet
            and (
                type(wallet.get("available_sen")) is not int
                or wallet.get("available_sen", -1) < 0
                or wallet.get("wallet_type") != "home"
                or wallet.get("property_id") != prop["id"]
                or wallet.get("monitoring_point_id") != point["id"]
                or wallet.get("currency") != "MYR"
                or wallet.get("status") != "active"
            )
        ):
            fail("UNKNOWN_FINANCIAL_EVIDENCE", "Wallet evidence needs review before conversion.")
        if tx.find("joinRequests", {"property_id": prop["id"], "status": "PENDING"}, limit=1):
            fail("PENDING_JOIN", "Resolve pending join requests before changing modes.")
        if wallet and wallet["available_sen"]:
            fail("FUNDED_WALLET", "Existing funds must be addressed before changing modes.")
        if tx.find(
            "walletOperations", {"destination_wallet_id": wallet_id, "status": "pending"}, limit=1
        ):
            fail("PENDING_OPERATION", "Complete pending funding before changing modes.")
        if tx.find("billingPeriods", {"property_id": prop["id"]}, limit=1):
            fail("BILLING_REVIEW_REQUIRED", "Existing billing history needs conversion review.")

    def list_children(
        self, p: Principal, property_id: str, kind: str, limit: int, after: str | None
    ) -> Record:
        def get(tx: UnitOfWork, now: str, op: str) -> Record:
            self.property(tx, p, property_id)
            if p.role == Role.TENANT:
                grant = self.grant(tx, p, property_id)
                ids = grant["unit_ids" if kind == "unit" else "monitoring_point_ids"]
                values = [
                    self.authorized(tx, p, kind, key)
                    for key in sorted(ids)
                    if not after or key > after
                ]
            else:
                values = tx.find(
                    COLLECTIONS[kind], {"property_id": property_id}, limit=limit + 1, after=after
                )
            return self.page(values, limit)

        return self.run(p, None, get)

    def create_invite(self, p: Principal, property_id: str, hours: int) -> Record:
        self.owner(p)
        code = secrets.token_urlsafe(32)
        key = digest(code)
        expires = (self.clock() + timedelta(hours=hours)).isoformat()

        def create(tx: UnitOfWork, now: str, op: str) -> Record:
            prop = self.property(tx, p, property_id)
            if prop.get("schema_version") == 2 and prop["usage"] != "RENTAL":
                fail("RENTAL_REQUIRED", "Only Rental properties accept tenants.")
            value = self.entity(
                p, key, now, {"property_id": property_id, "status": "ACTIVE", "expires_at": expires}
            )
            tx.put("joinCodes", key, value)
            return {**value, "code": code}

        return self.run(p, "INVITATION_CREATED", create)

    def list_owner_records(
        self, p: Principal, property_id: str, collection: str, limit: int, after: str | None
    ) -> Record:
        self.owner(p)

        def get(tx: UnitOfWork, now: str, op: str) -> Record:
            self.property(tx, p, property_id)
            return self.page(
                tx.find(collection, {"property_id": property_id}, limit=limit + 1, after=after),
                limit,
            )

        return self.run(p, None, get)

    def revoke_invite(self, p: Principal, property_id: str, key: str, expected: int) -> Record:
        self.owner(p)

        def revoke(tx: UnitOfWork, now: str, op: str) -> Record:
            self.property(tx, p, property_id)
            value = self.required(tx, "joinCodes", key)
            if value["property_id"] != property_id:
                fail("NOT_FOUND", "Invitation was not found.", 404)
            self.version(value, expected)
            value = {
                **value,
                "status": "REVOKED",
                "version": value["version"] + 1,
                "updated_at": now,
            }
            tx.put("joinCodes", key, value)
            return value

        return self.run(p, "INVITATION_REVOKED", revoke)

    def submit_join(self, p: Principal, code: str) -> Record:
        if p.role != Role.TENANT:
            fail("FORBIDDEN", "Tenant permission is required.", 403)
        current = self.clock()

        def attempt(tx: UnitOfWork) -> bool:
            key = digest(p.uid)
            value = tx.get("joinAttempts", key)
            count = (
                value["count"]
                if value
                and datetime.fromisoformat(value["window_at"]) + timedelta(minutes=10) > current
                else 0
            )
            if count >= 5:
                return False
            tx.put(
                "joinAttempts",
                key,
                {
                    "count": count + 1,
                    "window_at": value["window_at"] if count and value else current.isoformat(),
                },
            )
            return True

        if not self.repository.run(attempt):
            fail("JOIN_RATE_LIMITED", "Too many join attempts. Try again later.", 429)
        code_id = digest(code)

        def create(tx: UnitOfWork, now: str, key: str) -> Record:
            invite = tx.get("joinCodes", code_id)
            if (
                not invite
                or invite["status"] != "ACTIVE"
                or datetime.fromisoformat(invite["expires_at"]) <= current
            ):
                fail("INVALID_INVITATION", "Invitation is invalid or expired.", 422)
            prop = self.required(tx, "properties", invite["property_id"])
            if prop.get("lifecycle", "ACTIVE") != "ACTIVE":
                fail("INVALID_INVITATION", "Invitation is invalid or expired.", 422)
            if prop.get("schema_version") == 2 and prop["usage"] != "RENTAL":
                fail("RENTAL_REQUIRED", "Only Rental properties accept tenants.")
            if prop["owner_uid"] != invite["owner_uid"]:
                fail("INVALID_INVITATION", "Invitation is invalid or expired.", 422)
            guard_id = membership_key(prop["id"], p.uid)
            guard = tx.get("tenancyAccess", guard_id) or {
                "property_id": prop["id"],
                "tenant_uid": p.uid,
                "active_tenancy_id": None,
                "pending_request_id": None,
            }
            if guard["active_tenancy_id"]:
                fail("ACTIVE_TENANCY_EXISTS", "An active tenancy already exists for this property.")
            if guard["pending_request_id"]:
                return self.required(tx, "joinRequests", guard["pending_request_id"])
            value = self.entity(
                p,
                key,
                now,
                {
                    "property_id": prop["id"],
                    "tenant_uid": p.uid,
                    "status": "PENDING",
                    "tenancy_id": None,
                    "invitation_id": code_id,
                },
                owner_uid=prop["owner_uid"],
            )
            tx.put("joinRequests", key, value)
            tx.put("tenancyAccess", guard_id, {**guard, "pending_request_id": key})
            from eazy.notifications.events import emit

            emit(
                tx,
                "join:" + key,
                "JOIN_REQUEST",
                "A Tenant requested to join your Property",
                now,
                property_id=prop["id"],
                owner_only=True,
                target="tenants",
            )
            return value

        return self.run(p, "JOIN_REQUESTED", create)

    def list_my(self, p: Principal, collection: str, limit: int, after: str | None) -> Record:
        if p.role != Role.TENANT:
            fail("FORBIDDEN", "Tenant permission is required.", 403)
        filters: dict[str, Any] = {"tenant_uid": p.uid}
        if collection == "tenancies":
            filters["status"] = "ACTIVE"
        return self.run(
            p,
            None,
            lambda tx, now, op: self.page(
                tx.find(collection, filters, limit=limit + 1, after=after), limit
            ),
        )

    def decide_join(
        self,
        p: Principal,
        request_id: str,
        approve: bool,
        unit_ids: list[str],
        point_ids: list[str],
    ) -> Record:
        self.owner(p)

        def decide(tx: UnitOfWork, now: str, key: str) -> Record:
            request = self.authorized(tx, p, "join_request", request_id)
            guard_id = membership_key(request["property_id"], request["tenant_uid"])
            guard = self.required(tx, "tenancyAccess", guard_id)
            prop = self.property(tx, p, request["property_id"])
            selected_units, selected_points = list(unit_ids), list(point_ids)
            if approve and prop.get("schema_version") == 2:
                internal = self.effective_point(tx, p, prop["id"])
                if selected_units or (selected_points and selected_points != [internal["id"]]):
                    fail("PROPERTY_ONLY", "Approve the Property without selecting scopes.", 422)
                selected_units, selected_points = [], [internal["id"]]
            if request["status"] != "PENDING":
                if approve and request["status"] == "APPROVED":
                    lease = self.required(tx, "tenancies", request["tenancy_id"])
                    if (
                        lease["status"] == "ACTIVE"
                        and lease["unit_ids"] == sorted(selected_units)
                        and lease["monitoring_point_ids"] == sorted(selected_points)
                    ):
                        return lease
                if not approve and request["status"] == "REJECTED":
                    return request
                fail("REQUEST_ALREADY_DECIDED", "This request was already decided.")
            if guard["pending_request_id"] != request_id or guard["active_tenancy_id"]:
                fail("MEMBERSHIP_CONFLICT", "Membership changed. Refresh before deciding.")
            if approve:
                prop = self.property(tx, p, request["property_id"])
                global_id = digest("tenant-membership:" + request["tenant_uid"])
                membership = tx.get("tenantMemberships", global_id)
                existing = tx.find(
                    "tenancies", {"tenant_uid": request["tenant_uid"], "status": "ACTIVE"}, limit=2
                )
                if (membership and membership.get("active_tenancy_id")) or existing:
                    fail("ACTIVE_TENANCY_EXISTS", "Tenant already has an active Property.")
                for unit in selected_units:
                    self.relation(tx, "units", unit, request["property_id"])
                for point in selected_points:
                    self.relation(tx, "monitoringPoints", point, request["property_id"])
                lease = self.entity(
                    p,
                    key,
                    now,
                    {
                        "property_id": request["property_id"],
                        "tenant_uid": request["tenant_uid"],
                        "status": "ACTIVE",
                        "unit_ids": sorted(selected_units),
                        "monitoring_point_ids": sorted(selected_points),
                        "auth_version": 1,
                        "ended_at": None,
                        "join_request_id": request_id,
                    },
                )
                tx.put("tenancies", key, lease)
                tx.put(
                    "tenantMemberships",
                    global_id,
                    {
                        "id": global_id,
                        "tenant_uid": request["tenant_uid"],
                        "active_tenancy_id": key,
                        "property_id": prop["id"],
                    },
                )
                guard = {**guard, "active_tenancy_id": key}
            request = {
                **request,
                "status": "APPROVED" if approve else "REJECTED",
                "tenancy_id": key if approve else None,
                "version": request["version"] + 1,
                "updated_at": now,
            }
            tx.put("joinRequests", request_id, request)
            tx.put("tenancyAccess", guard_id, {**guard, "pending_request_id": None})
            from eazy.notifications.events import emit

            emit(
                tx,
                "join-decision:" + request_id,
                "JOIN_APPROVED" if approve else "JOIN_REJECTED",
                "Your Property request was approved"
                if approve
                else "Your Property request was rejected",
                now,
                recipient_uid=request["tenant_uid"],
                target="property",
            )
            return lease if approve else request

        return self.run(p, "JOIN_DECISION", decide)

    def end_tenancy(self, p: Principal, key: str, expected: int, reason: str) -> Record:
        self.owner(p)

        def end(tx: UnitOfWork, now: str, op: str) -> Record:
            lease = self.authorized(tx, p, "tenancy", key)
            self.version(lease, expected)
            if lease["status"] == "ENDED":
                return lease
            guard_id = membership_key(lease["property_id"], lease["tenant_uid"])
            guard = self.required(tx, "tenancyAccess", guard_id)
            if guard["active_tenancy_id"] != key:
                fail("MEMBERSHIP_CONFLICT", "Membership changed. Refresh before ending.")
            lease = {
                **lease,
                "status": "ENDED",
                "ended_at": now,
                "ended_reason": reason,
                "version": lease["version"] + 1,
                "auth_version": lease["auth_version"] + 1,
                "updated_at": now,
            }
            tx.put("tenancies", key, lease)
            tx.put("tenancyAccess", guard_id, {**guard, "active_tenancy_id": None})
            global_id = digest("tenant-membership:" + lease["tenant_uid"])
            membership = tx.get("tenantMemberships", global_id)
            if membership and membership.get("active_tenancy_id") == key:
                tx.put(
                    "tenantMemberships",
                    global_id,
                    {**membership, "active_tenancy_id": None, "property_id": None},
                )
            return lease

        return self.run(p, "TENANCY_ENDED", end)

    def provision_local_device(self, p: Principal, name: str, key: str) -> Record:
        self.owner(p)

        def create(tx: UnitOfWork, now: str, op: str) -> Record:
            existing = tx.get("devices", key)
            if existing:
                if existing["owner_uid"] != p.uid:
                    fail("DEVICE_CONFLICT", "Device identity already belongs to another account.")
                return existing
            value = self.entity(
                p,
                key,
                now,
                {
                    "name": name,
                    "provisioning_status": "LOCAL_TEST_ONLY",
                    "control_capable": False,
                    "active_binding_id": None,
                },
            )
            tx.put("devices", key, value)
            return value

        return self.run(p, "DEVICE_TEST_PROVISIONED", create)

    def list_devices(self, p: Principal, limit: int, after: str | None) -> Record:
        self.owner(p)
        return self.run(
            p,
            None,
            lambda tx, now, op: self.page(
                tx.find("devices", {"owner_uid": p.uid}, limit=limit + 1, after=after), limit
            ),
        )

    def bind_device(
        self, p: Principal, point_id: str, device_id: str | None, expected: int
    ) -> Record:
        self.owner(p)

        def assign(tx: UnitOfWork, now: str, key: str) -> Record:
            point = self.authorized(tx, p, "monitoring_point", point_id)
            self.version(point, expected)
            device = self.authorized(tx, p, "device", device_id) if device_id else None
            old = (
                self.required(tx, "deviceBindings", point["active_binding_id"])
                if point["active_binding_id"]
                else None
            )
            if device and device["active_binding_id"]:
                fail("DEVICE_ALREADY_ASSIGNED", "Device already has an active assignment.")
            old_device = self.required(tx, "devices", old["device_id"]) if old else None
            if old and old_device:
                tx.put(
                    "deviceBindings",
                    old["id"],
                    {
                        **old,
                        "status": "ENDED",
                        "valid_to": now,
                        "updated_at": now,
                        "version": old["version"] + 1,
                    },
                )
                tx.put(
                    "devices",
                    old_device["id"],
                    {
                        **old_device,
                        "active_binding_id": None,
                        "version": old_device["version"] + 1,
                        "updated_at": now,
                    },
                )
            if device:
                binding = self.entity(
                    p,
                    key,
                    now,
                    {
                        "property_id": point["property_id"],
                        "monitoring_point_id": point_id,
                        "device_id": device["id"],
                        "status": "ACTIVE",
                        "valid_from": now,
                        "valid_to": None,
                        "energy_epoch": key,
                    },
                )
                tx.put("deviceBindings", key, binding)
                tx.put(
                    "devices",
                    device["id"],
                    {
                        **device,
                        "active_binding_id": key,
                        "version": device["version"] + 1,
                        "updated_at": now,
                    },
                )
            point = {
                **point,
                "active_binding_id": key if device else None,
                "version": point["version"] + 1,
                "updated_at": now,
            }
            tx.put("monitoringPoints", point_id, point)
            return point

        return self.run(p, "DEVICE_ASSIGNMENT_CHANGED", assign)

    def list_bindings(self, p: Principal, point_id: str, limit: int, after: str | None) -> Record:
        def get(tx: UnitOfWork, now: str, op: str) -> Record:
            point = self.authorized(tx, p, "monitoring_point", point_id)
            if p.role == Role.TENANT:
                binding = (
                    tx.get("deviceBindings", point["active_binding_id"])
                    if point["active_binding_id"]
                    else None
                )
                return {"items": [binding] if binding else [], "next_cursor": None}
            return self.page(
                tx.find(
                    "deviceBindings",
                    {"monitoring_point_id": point_id},
                    limit=limit + 1,
                    after=after,
                ),
                limit,
            )

        return self.run(p, None, get)

    def list_unit_tenancies(
        self, p: Principal, unit_id: str, limit: int, after: str | None
    ) -> Record:
        self.owner(p)

        def get(tx: UnitOfWork, now: str, op: str) -> Record:
            unit = self.authorized(tx, p, "unit", unit_id)
            return self.page(
                tx.find(
                    "tenancies",
                    {"property_id": unit["property_id"], "unit_ids": [unit_id]},
                    limit=limit + 1,
                    after=after,
                ),
                limit,
            )

        return self.run(p, None, get)

    def removal_review(self, tx: UnitOfWork, p: Principal, key: str) -> Record:
        self.owner(p)
        prop = self.property(tx, p, key)
        if prop.get("schema_version") != 2:
            return {
                "property_id": key,
                "property_version": prop["version"],
                "can_delete": False,
                "code": "LEGACY_REVIEW_REQUIRED",
                "message": "Historical scopes require review.",
                "dependencies": {},
                "financial_records": None,
            }
        point = self.effective_point(tx, p, key)
        wallet_id = digest("home:" + point["id"])
        wallet = tx.get("wallets", wallet_id)
        bills = tx.find("billingPeriods", {"property_id": key}, limit=51)
        historical = tx.find("ledgerTransactions", {"wallet_ids": [wallet_id]}, limit=1)
        dependencies = {
            "active_tenants": bool(
                tx.find("tenancies", {"property_id": key, "status": "ACTIVE"}, limit=1)
            ),
            "active_meter": bool(
                point["active_binding_id"]
                or tx.find("deviceBindings", {"property_id": key, "status": "ACTIVE"}, limit=1)
            ),
            "available_funds": bool(wallet and wallet.get("available_sen")),
            "outstanding": any(row.get("outstanding_sen", 0) for row in bills),
            "pending_funding": bool(
                tx.find(
                    "walletOperations",
                    {"destination_wallet_id": wallet_id, "status": "pending"},
                    limit=1,
                )
            ),
            "pending_joins": bool(
                tx.find("joinRequests", {"property_id": key, "status": "PENDING"}, limit=1)
            ),
            "unknown_financial_evidence": (
                len(bills) > 50
                or bool(historical and not wallet)
                or bool(
                    wallet
                    and (
                        type(wallet.get("available_sen")) is not int
                        or wallet.get("available_sen", -1) < 0
                        or wallet.get("wallet_type") != "home"
                        or wallet.get("property_id") != key
                        or wallet.get("monitoring_point_id") != point["id"]
                        or wallet.get("currency") != "MYR"
                        or wallet.get("status") != "active"
                    )
                )
                or any(
                    type(row.get("outstanding_sen")) is not int
                    or row.get("outstanding_sen", -1) < 0
                    or row.get("status") not in {"OPEN", "CLOSED"}
                    for row in bills
                )
            ),
        }
        allowed = not any(
            value for name, value in dependencies.items() if name != "available_funds"
        )
        return {
            "property_id": key,
            "property_version": prop["version"],
            "can_delete": allowed,
            "code": "READY" if allowed else "DEPENDENCIES_PRESENT",
            "message": "Home Wallet balance and history will be retained."
            if allowed
            else "Resolve the listed dependencies first.",
            "dependencies": dependencies,
            "financial_records": bool(historical),
        }

    def remove_property(self, p: Principal, key: str, expected: int) -> Record:
        self.owner(p)
        now = self.clock().isoformat()

        def remove(tx: UnitOfWork) -> Record:
            prop = self.required(tx, "properties", key)
            if prop["owner_uid"] != p.uid:
                fail("NOT_FOUND", "Property was not found.", 404)
            if prop.get("lifecycle") == "REMOVED":
                return prop
            self.version(prop, expected)
            review = self.removal_review(tx, p, key)
            if not review["can_delete"]:
                fail("REMOVAL_BLOCKED", review["message"])
            point = self.required(tx, "monitoringPoints", prop["monitoring_point_id"])
            state = tx.get("supplyPolicies", key)
            if state and (state.get("command") or {}).get("status") == "QUEUED":
                fail("PENDING_COMMAND", "Wait for the pending simulated command to resolve.")
            result = {
                **prop,
                "lifecycle": "REMOVED",
                "removed_at": now,
                "version": prop["version"] + 1,
                "updated_at": now,
            }
            tx.put("properties", key, result)
            tx.put(
                "monitoringPoints",
                point["id"],
                {
                    **point,
                    "lifecycle": "REMOVED",
                    "version": point["version"] + 1,
                    "updated_at": now,
                },
            )
            event = digest("property-removed:" + key)
            tx.create(
                "auditEvents",
                event,
                {
                    "id": event,
                    "property_id": key,
                    "actor_uid": p.uid,
                    "action": "PROPERTY_REMOVED",
                    "created_at": now,
                    "history_retained": True,
                },
            )
            return result

        return self.repository.run(remove)
