"""Operator-only synthetic Virtual Meter evidence for the owned browser harness."""

import argparse
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from eazy.config import Settings
from eazy.domain import Principal, Role
from eazy.management.firestore import FirestoreManagementRepository
from eazy.management.service import ManagementService
from eazy.telemetry.models import Observation
from eazy.telemetry.rtdb import RtdbProjection
from eazy.telemetry.service import TelemetryService


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("uid")
    p.add_argument("property")
    args = p.parse_args()
    config = Settings(_env_file=None)
    if config.project_id != "demo-eazy-local" or not config.use_emulators or config.is_staging:
        raise ValueError("Owned demo emulators required")
    actor = Principal(args.uid, Role.OWNER)
    repo = FirestoreManagementRepository(config)
    try:
        now = datetime.now(UTC)
        at = now - timedelta(seconds=120)
        management = ManagementService(repo, clock=lambda: at)
        point = repo.run(lambda tx: management.effective_point(tx, actor, args.property))
        device = management.provision_local_device(actor, "Synthetic Virtual Meter", uuid4().hex)
        point = management.bind_device(actor, point["id"], device["id"], point["version"])
        telemetry = TelemetryService(repo, RtdbProjection(config), lambda: at)
        for seq, energy in enumerate(["100", "100.02"]):
            at = now - timedelta(seconds=120 if seq == 0 else 0)
            reading = Observation.model_validate(
                {
                    "device_id": device["id"],
                    "monitoring_point_id": point["id"],
                    "binding_id": point["active_binding_id"],
                    "energy_epoch": point["active_binding_id"],
                    "sequence": seq,
                    "measured_at": at.isoformat(),
                    "voltage_v": "240",
                    "current_a": "2.5",
                    "power_w": "600",
                    "cumulative_kwh": energy,
                }
            )
            assert telemetry.ingest_local(actor, reading)["quality"] == "ACCEPTED"
        live = telemetry.live(actor, point["id"])
        assert live["freshness"] == "FRESH" and live["projection_status"] == "SYNCED"
        print(
            json.dumps(
                {
                    "synthetic": True,
                    "observed_kwh": "0.02",
                    "power_w": "600",
                    "rtdb_projection": live["projection_status"],
                }
            )
        )
    finally:
        repo.close()


if __name__ == "__main__":
    main()
