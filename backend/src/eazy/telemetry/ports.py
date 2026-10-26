from typing import Protocol

from eazy.management.ports import Record


class LatestProjection(Protocol):
    def advance(self, reading: Record) -> None: ...
    def read(self, point_id: str, binding_id: str) -> Record | None: ...
