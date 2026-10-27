"""Transaction boundary shared by domain services and persistence adapters."""

from collections.abc import Callable
from typing import Any, Protocol, TypeVar

Record = dict[str, Any]
R = TypeVar("R")


class UnitOfWork(Protocol):
    def get(self, collection: str, key: str) -> Record | None: ...

    def find(
        self, collection: str, filters: dict[str, Any], *, limit: int = 51, after: str | None = None
    ) -> list[Record]: ...

    def wallet_history(
        self, wallet_id: str, *, limit: int = 51, after: tuple[str, str] | None = None
    ) -> list[Record]: ...

    def create(self, collection: str, key: str, value: Record) -> None: ...

    def put(self, collection: str, key: str, value: Record) -> None: ...


class ManagementRepository(Protocol):
    def run(self, operation: Callable[[UnitOfWork], R]) -> R:
        """Run all reads and buffered writes in one serializable transaction."""
        ...
