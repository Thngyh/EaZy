"""Emulator-only Firestore adapter; no ambient credential or network fallback."""

import os
from collections.abc import Callable
from typing import Any, cast

from google.api_core.exceptions import Aborted
from google.auth.credentials import AnonymousCredentials
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from eazy.config import Settings
from eazy.domain import AppError, Principal, Resource
from eazy.management.ports import R, Record, UnitOfWork


class FirestoreUnitOfWork:
    def __init__(self, client: Any, transaction: Any) -> None:
        self.client = client
        self.transaction = transaction
        self.creates: set[tuple[str, str]] = set()
        self.pending: dict[tuple[str, str], Record] = {}

    def get(self, collection: str, key: str) -> Record | None:
        if (collection, key) in self.pending:
            return dict(self.pending[collection, key])
        snapshot = (
            self.client.collection(collection).document(key).get(transaction=self.transaction)
        )
        return cast(Record, snapshot.to_dict()) if snapshot.exists else None

    def find(
        self, collection: str, filters: dict[str, Any], *, limit: int = 51, after: str | None = None
    ) -> list[Record]:
        query = self.client.collection(collection)
        for field, value in filters.items():
            query = query.where(
                filter=FieldFilter(
                    field,
                    "array_contains" if isinstance(value, list) else "==",
                    value[0] if isinstance(value, list) else value,
                )
            )
        query = query.order_by("__name__").limit(limit)
        if after:
            query = query.start_after(
                {"__name__": self.client.collection(collection).document(after)}
            )
        return [cast(Record, snap.to_dict()) for snap in query.stream(transaction=self.transaction)]

    def wallet_history(
        self, wallet_id: str, *, limit: int = 51, after: tuple[str, str] | None = None
    ) -> list[Record]:
        collection = self.client.collection("walletTransactions")
        query = (
            collection.where(filter=FieldFilter("wallet_id", "==", wallet_id))
            .order_by("posted_at", direction=firestore.Query.DESCENDING)
            .order_by("__name__", direction=firestore.Query.DESCENDING)
            .limit(limit)
        )
        if after:
            query = query.start_after(
                {"posted_at": after[0], "__name__": collection.document(after[1])}
            )
        return [cast(Record, snap.to_dict()) for snap in query.stream(transaction=self.transaction)]

    def create(self, collection: str, key: str, value: Record) -> None:
        self.creates.add((collection, key))
        self.pending[collection, key] = dict(value)

    def put(self, collection: str, key: str, value: Record) -> None:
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
        self.pending[collection, key] = dict(value)

    def flush(self) -> None:
        for (collection, key), value in self.pending.items():
            reference = self.client.collection(collection).document(key)
            if (collection, key) in self.creates:
                self.transaction.create(reference, value)
            else:
                self.transaction.set(reference, value)


class FirestoreManagementRepository:
    unavailable_message = "Local data service is unavailable."

    def __init__(self, settings: Settings) -> None:
        self.host = settings.local_hosts[1]
        os.environ["FIRESTORE_EMULATOR_HOST"] = self.host
        self.client = firestore.Client(
            project=settings.project_id,
            credentials=AnonymousCredentials(),  # type: ignore[no-untyped-call]
        )

    def close(self) -> None:
        self.client.close()  # type: ignore[no-untyped-call]  # Vendor SDK boundary.

    def _assert_configuration(self) -> None:
        if os.environ.get("FIRESTORE_EMULATOR_HOST") != self.host:
            raise AppError(
                "EMULATOR_CONFIGURATION_CHANGED", "Local database settings changed.", 503
            )

    def run(self, operation: Callable[[UnitOfWork], R]) -> R:
        self._assert_configuration()
        attempts = 0

        while attempts < 5:
            callback_abort: Aborted | None = None

            def execute(transaction: Any) -> R:
                nonlocal attempts, callback_abort
                attempts += 1
                unit = FirestoreUnitOfWork(self.client, transaction)
                try:
                    result = operation(unit)
                    unit.flush()
                    return result
                except Aborted as error:
                    # The SDK retries commit aborts, but not callback/read aborts.
                    callback_abort = error
                    raise

            try:
                # Share one five-attempt budget with the SDK's commit retry loop.
                return cast(
                    R,
                    firestore.transactional(execute)(
                        self.client.transaction(max_attempts=5 - attempts)
                    ),
                )
            except AppError:
                raise
            except Aborted as error:
                # Do not replay begin/rollback errors or uncertain commit failures.
                if error is not callback_abort or attempts >= 5:
                    break
            except Exception:
                break
            self._assert_configuration()

        raise AppError("DATABASE_UNAVAILABLE", self.unavailable_message, 503, True) from None


class FirestoreScopeRepository:
    def __init__(self, repository: FirestoreManagementRepository) -> None:
        self.repository = repository

    def has_current_access(self, principal: Principal, resource: Resource) -> bool:
        from eazy.management.service import ManagementService

        try:
            ManagementService(self.repository).read(principal, resource.kind, resource.id)
            return True
        except AppError as error:
            if error.status in {403, 404}:
                return False
            raise
