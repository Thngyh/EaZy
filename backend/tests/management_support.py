"""Explicit in-memory test double. The running application always uses Firestore."""

from copy import deepcopy
from threading import RLock

from eazy.domain import AppError, Role


class MemoryUnit:
    def __init__(self, records):
        self.records = records

    def get(self, collection, key):
        return deepcopy(self.records.get((collection, key)))

    def create(self, collection, key, value):
        if (collection, key) in self.records:
            raise AppError("IMMUTABLE_CONFLICT", "Record already exists.", 409)
        self.records[collection, key] = deepcopy(value)

    def put(self, collection, key, value):
        if collection in {
            "ledgerTransactions",
            "walletTransactions",
            "financialAuditEvents",
            "financialDecisions",
            "billingAssessments",
            "billClosures",
            "billingSettlements",
        }:
            raise AppError("IMMUTABLE_RECORD", "Financial evidence is create-only.", 409)
        self.records[collection, key] = deepcopy(value)

    def wallet_history(self, wallet_id, *, limit=51, after=None):
        values = [
            deepcopy(value)
            for (collection, key), value in self.records.items()
            if collection == "walletTransactions"
            and value["wallet_id"] == wallet_id
            and (after is None or (value["posted_at"], key) < after)
        ]
        return sorted(values, key=lambda row: (row["posted_at"], row["id"]), reverse=True)[:limit]

    def find(self, collection, filters, *, limit=51, after=None):
        def matches(value):
            return all(
                expected[0] in value.get(field, [])
                if isinstance(expected, list)
                else value.get(field) == expected
                for field, expected in filters.items()
            )

        values = [
            deepcopy(v)
            for (c, key), v in self.records.items()
            if c == collection and (not after or key > after) and matches(v)
        ]
        return sorted(values, key=lambda v: v["id"])[:limit]


class MemoryRepository:
    def __init__(self):
        self.records = {}
        self.lock = RLock()

    def run(self, operation):
        with self.lock:
            snapshot = deepcopy(self.records)
            result = operation(MemoryUnit(snapshot))
            self.records = snapshot
            return result


class FixtureIdentity:
    roles = {
        "owner-a": Role.OWNER,
        "owner-b": Role.OWNER,
        "tenant-a": Role.TENANT,
        "tenant-b": Role.TENANT,
    }

    def verify(self, token):
        if token not in self.roles:
            raise AppError("INVALID_IDENTITY", "Invalid identity.", 401)
        return token

    def current_role(self, uid):
        return self.roles.get(uid)


class QueryTransport:
    """SDK query transport double supporting new global membership lookups.

    Existing retry/commit/security assertions still run against the genuine adapter.
    """

    def __init__(self, client, name, document):
        self.client, self.name, self.document_factory = client, name, document
        self.filters = []
        self.maximum = 51
        self.after = None

    def document(self, key):
        return self.document_factory(key)

    def where(self, *, filter):
        self.filters.append(filter)
        return self

    def order_by(self, *args, **kwargs):
        return self

    def limit(self, value):
        self.maximum = value
        return self

    def start_after(self, value):
        self.after = value["__name__"].key
        return self

    def stream(self, *, transaction):
        records = getattr(transaction, "snapshot", self.client.records)
        keys = []
        for (collection, key), row in records.items():
            if collection != self.name or (self.after and key <= self.after):
                continue
            if all(
                f.value in row.get(f.field_path, [])
                if f.op_string == "array_contains"
                else row.get(f.field_path) == f.value
                for f in self.filters
            ):
                keys.append(key)
        return iter(
            [
                self.document(key).get(transaction=transaction)
                for key in sorted(keys)[: self.maximum]
            ]
        )


def seed_legacy_scope(repository, actor, route, body):
    """Trusted historical fixture import; retired public creation APIs stay denied."""
    from eazy.management.service import ManagementService

    service = ManagementService(repository)
    if route == "properties":
        return service.create_property(actor, {"address": "", "description": "", **body})
    parts = route.split("/")
    if len(parts) == 3 and parts[0] == "properties" and parts[2] in {"units", "monitoring-points"}:
        return service.create_child(
            actor,
            parts[1],
            "unit" if parts[2] == "units" else "monitoring_point",
            {
                "description": "",
                **(
                    {"unit_id": None, "prepaid_enabled": False}
                    if parts[2] == "monitoring-points"
                    else {}
                ),
                **body,
            },
        )
    return None
