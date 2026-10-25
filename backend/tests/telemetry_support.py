from copy import deepcopy
from datetime import UTC, datetime, timedelta
from threading import RLock
from uuid import uuid4

from eazy.domain import Principal, Role
from eazy.management.service import ManagementService
from eazy.telemetry.models import Observation
from eazy.telemetry.service import TelemetryService


class MemoryProjection:
    def __init__(self):
        self.values = {}
        self.fail = False
        self.lock = RLock()

    def advance(self, reading):
        with self.lock:
            if self.fail:
                raise TimeoutError("Explicit projection test failure")
            key = reading["monitoring_point_id"], reading["binding_id"]
            old = self.values.get(key)
            if not old or reading["sequence"] > old["sequence"]:
                self.values[key] = deepcopy(reading)

    def read(self, point_id, binding_id):
        if self.fail:
            raise TimeoutError("Explicit projection test failure")
        return deepcopy(self.values.get((point_id, binding_id)))


class Rig:
    def __init__(self, repository, projection, uid="owner-a", at=None):
        self.repo, self.projection = repository, projection
        self.at = at or datetime(2026, 10, 25, 4, 0, tzinfo=UTC)
        self.owner = Principal(uid, Role.OWNER)
        self.management = ManagementService(repository, clock=lambda: self.at)
        self.telemetry = TelemetryService(repository, projection, clock=lambda: self.at)
        self.property = self.management.create_property(
            self.owner, {"name": "Test", "address": "", "description": ""}
        )
        self.point = self.management.create_child(
            self.owner,
            self.property["id"],
            "monitoring_point",
            {"name": "Any name", "description": "", "unit_id": None, "prepaid_enabled": False},
        )
        self.device = self.management.provision_local_device(
            self.owner, "Synthetic device", uuid4().hex
        )
        self.point = self.management.bind_device(self.owner, self.point["id"], self.device["id"], 1)
        self.initial = self.at

    def row(self, sequence=0, energy="100", seconds=None, **changes):
        return Observation.model_validate(
            {
                "device_id": self.device["id"],
                "monitoring_point_id": self.point["id"],
                "binding_id": self.point["active_binding_id"],
                "energy_epoch": self.point["active_binding_id"],
                "sequence": sequence,
                "measured_at": (
                    self.initial
                    + timedelta(seconds=seconds if seconds is not None else sequence * 10)
                ).isoformat(),
                "voltage_v": "240",
                "current_a": "1.5",
                "power_w": "360",
                "cumulative_kwh": energy,
                "units": "V,A,W,kWh",
                "connectivity": "ONLINE",
                **changes,
            }
        )

    def accept(self, row):
        self.at = max(self.at, row.measured_at)
        return self.telemetry.ingest_local(self.owner, row)

    def records(self, collection):
        return self.repo.run(lambda tx: tx.find(collection, {}, limit=1000))
