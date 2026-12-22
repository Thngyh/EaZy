"""Local RTDB REST adapter. Binding partitions prevent replacement-worker races."""

from typing import cast
from urllib.parse import quote

import httpx

from eazy.config import Settings
from eazy.management.ports import Record


class RtdbProjection:
    def __init__(self, settings: Settings) -> None:
        self.base = f"http://{settings.local_hosts[2]}"
        self.namespace = settings.project_id
        self.params = {"ns": self.namespace}

    def headers(self) -> dict[str, str]:
        return {"Authorization": "Bearer owner"}

    def path(self, point_id: str, binding_id: str) -> str:
        return f"{self.base}/live/{quote(point_id, safe='')}/{quote(binding_id, safe='')}.json"

    def read(self, point_id: str, binding_id: str) -> Record | None:
        response = httpx.get(
            self.path(point_id, binding_id),
            params=self.params,
            headers=self.headers(),
            timeout=5,
        )
        response.raise_for_status()
        value = response.json()
        return cast(Record, value) if isinstance(value, dict) else None

    def advance(self, reading: Record) -> None:
        # Emulator administrative credential only; never deployed or exposed to clients.
        path = self.path(reading["monitoring_point_id"], reading["binding_id"])
        with httpx.Client(timeout=5) as client:
            for _ in range(5):
                response = client.get(
                    path,
                    params=self.params,
                    headers={**self.headers(), "X-Firebase-ETag": "true"},
                )
                response.raise_for_status()
                current = response.json()
                if isinstance(current, dict) and current["sequence"] >= reading["sequence"]:
                    return
                result = client.put(
                    path,
                    params=self.params,
                    json=reading,
                    headers={**self.headers(), "if-match": response.headers["ETag"]},
                )
                if result.status_code == 412:
                    continue
                result.raise_for_status()
                return
        raise RuntimeError("Local projection contention; retry durable pending intent")
