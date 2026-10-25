"""Local RTDB REST adapter. Binding partitions prevent replacement-worker races."""

from typing import cast
from urllib.parse import quote

import httpx

from eazy.config import Settings
from eazy.management.ports import Record


class RtdbProjection:
    def __init__(self, settings: Settings) -> None:
        self.base = f"http://{settings.database_host}"
        self.namespace = settings.project_id

    def path(self, point_id: str, binding_id: str) -> str:
        return f"{self.base}/live/{quote(point_id, safe='')}/{quote(binding_id, safe='')}.json"

    def read(self, point_id: str, binding_id: str) -> Record | None:
        response = httpx.get(
            self.path(point_id, binding_id),
            params={"ns": self.namespace},
            headers={"Authorization": "Bearer owner"},
            timeout=5,
        )
        response.raise_for_status()
        value = response.json()
        return cast(Record, value) if isinstance(value, dict) else None

    def advance(self, reading: Record) -> None:
        # Emulator administrative credential only; never deployed or exposed to clients.
        path = self.path(reading["monitoring_point_id"], reading["binding_id"])
        headers = {"Authorization": "Bearer owner", "X-Firebase-ETag": "true"}
        with httpx.Client(timeout=5) as client:
            for _ in range(5):
                response = client.get(path, params={"ns": self.namespace}, headers=headers)
                response.raise_for_status()
                current = response.json()
                if isinstance(current, dict) and current["sequence"] >= reading["sequence"]:
                    return
                result = client.put(
                    path,
                    params={"ns": self.namespace},
                    json=reading,
                    headers={"Authorization": "Bearer owner", "if-match": response.headers["ETag"]},
                )
                if result.status_code == 412:
                    continue
                result.raise_for_status()
                return
        raise RuntimeError("Local projection contention; retry durable pending intent")
