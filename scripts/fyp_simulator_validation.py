"""Bounded existing-simulator scenarios on a separate synthetic point; no new ingestion."""

import json
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from eazy.config import Settings
from eazy.domain import Principal, Role
from eazy.management.firestore import FirestoreManagementRepository
from eazy.management.service import ManagementService
from eazy.telemetry.rtdb import RtdbProjection
from eazy.telemetry.service import TelemetryService


def main():
    out = Path(os.environ["EAZY_WEB_EVIDENCE_DIR"]).resolve()
    assert out.is_relative_to(Path("/tmp"))
    config = Settings(_env_file=None)
    assert config.project_id == "demo-eazy-local" and not config.is_staging
    assert not config.financial_simulation and not config.device_telemetry_enabled
    private = json.loads((out / "demo/private-synthetic-logins.json").read_text())
    repository = FirestoreManagementRepository(config)
    try:
        actor = Principal(private["owner"]["uid"], Role.OWNER)
        management = ManagementService(repository)
        point = management.create_child(
            actor,
            private["resources"]["property_id"],
            "monitoring_point",
            {
                "name": "Quality scenario virtual meter",
                "description": "Synthetic quality validation only",
                "unit_id": None,
                "prepaid_enabled": False,
            },
        )
        device = management.provision_local_device(
            actor, "Quality LOCAL_TEST_ONLY meter", uuid4().hex
        )
        point = management.bind_device(actor, point["id"], device["id"], 1)
        telemetry = TelemetryService(repository, RtdbProjection(config))
        results = []
        for scenario in [
            "normal",
            "reduced",
            "zero",
            "network-retry",
            "stops",
            "out-of-order",
            "invalid",
            "counter-reset",
        ]:
            command = [
                sys.executable,
                "-m",
                "simulator.run",
                "--owner-uid",
                actor.uid,
                "--point-id",
                point["id"],
                "--scenario",
                scenario,
                "--interval-seconds",
                "1",
                "--count",
                "3",
            ]
            r = subprocess.run(
                command,
                cwd=Path(__file__).resolve().parents[1],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            (out / ("scenario-" + scenario + ".log")).write_text(r.stdout + r.stderr)
            assert r.returncode == 0, f"Original simulator scenario {scenario} failed"
            rows = [
                json.loads(line)
                for line in r.stdout.splitlines()
                if line.startswith("{")
            ]
            qualities = [row["quality"] for row in rows]
            assert "ACCEPTED" in qualities
            if scenario == "network-retry":
                assert "DUPLICATE" in qualities
                assert any(row.get("projection_status") == "PENDING" for row in rows)
                assert (
                    telemetry.live(actor, point["id"])["projection_status"] == "SYNCED"
                )
            if scenario == "zero":
                assert (
                    telemetry.live(actor, point["id"])["latest"]["power_w"]
                    == "0.000000000"
                )
            if scenario in ("out-of-order", "invalid"):
                assert "REJECTED" in qualities
            if scenario == "counter-reset":
                assert "QUARANTINED" in qualities
                assert telemetry.live(actor, point["id"])["quality"] == "QUARANTINED"
            results.append(
                {
                    "scenario": scenario,
                    "exit": r.returncode,
                    "qualities": qualities,
                    "physical_supply": "UNKNOWN",
                }
            )
        (out / "simulator-scenarios.json").write_text(
            json.dumps(
                {"result": "PASS", "point_id": point["id"], "results": results},
                indent=2,
            )
            + "\n"
        )
        print(json.dumps({"result": "PASS", "scenarios": len(results)}))
    finally:
        repository.close()


if __name__ == "__main__":
    main()
