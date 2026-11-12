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
            "deviceEventReceipts",
            "deviceStatusEvents",
            "deviceCredentialEvents",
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
