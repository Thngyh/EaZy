"""Local operator entrypoint. Firebase emulator admin access is the trust boundary."""

import argparse
import json
import time
from datetime import UTC, datetime
from decimal import Decimal

from eazy.alerts.service import AlertService
from eazy.config import load_settings
from eazy.domain import Principal, Role
from eazy.firebase_identity import FirebaseIdentityAdapter
from eazy.management.firestore import FirestoreManagementRepository
from eazy.management.ports import Record
from eazy.management.service import ManagementService
from eazy.telemetry.models import Observation
from eazy.telemetry.ports import LatestProjection
from eazy.telemetry.rtdb import RtdbProjection
from eazy.telemetry.service import TelemetryService
from pydantic import ValidationError

from simulator.scenarios import SCENARIOS, fixtures


class FailOnceProjection:
    """Explicit synthetic network failure after durable acceptance, then real RTDB."""

    def __init__(self, target: LatestProjection) -> None:
        self.target, self.failed = target, False

    def advance(self, reading: Record) -> None:
        if not self.failed:
            self.failed = True
            raise TimeoutError("Simulated RTDB network failure")
        self.target.advance(reading)

    def read(self, point_id: str, binding_id: str) -> Record | None:
        return self.target.read(point_id, binding_id)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner-uid", required=True)
    parser.add_argument("--point-id")
    parser.add_argument("--scenario", choices=SCENARIOS, default="normal")
    parser.add_argument("--interval-seconds", type=int, default=10)
    parser.add_argument("--count", type=int, default=4)
    parser.add_argument("--baseline-kwh", default="100")
    parser.add_argument("--recover", action="store_true")
    parser.add_argument(
        "--evaluate-alerts",
        action="store_true",
        help="Explicit local in-app rule evaluation after each observation; no external delivery",
    )
    parser.add_argument("--cursor", help="Recovery continuation binding ID")
    parser.add_argument(
        "--file",
        help="Replay explicit JSONL observations, no automatic clock rewriting",
    )
    parser.add_argument(
        "--replacement-device-id", help="Existing owned, unassigned logical device"
    )
    args = parser.parse_args()
    config = (
        load_settings()
    )  # Loopback/demo emulator settings only; production fails closed.
    identity = FirebaseIdentityAdapter(config)
    repository = FirestoreManagementRepository(config)
    try:
        if identity.current_role(args.owner_uid) != Role.OWNER:
            raise RuntimeError(
                "Operator target must currently be an OWNER in Firebase Auth."
            )
        actor = Principal(args.owner_uid, Role.OWNER)
        management = ManagementService(repository)
        projection: LatestProjection = RtdbProjection(config)
        if args.scenario == "network-retry":
            projection = FailOnceProjection(projection)
        service = TelemetryService(repository, projection)

        def ingest(observation: Observation) -> None:
            print(json.dumps(service.ingest_local(actor, observation)))
            if args.evaluate_alerts:
                print(
                    json.dumps(
                        {
                            "rule_evaluation": AlertService(repository).evaluate(
                                actor, observation.monitoring_point_id
                            )
                        }
                    )
                )

        if args.recover:
            print(json.dumps(service.recover(after=args.cursor)))
            return
        if not args.point_id:
            parser.error("--point-id is required for ingestion")
        point = management.read(actor, "monitoring_point", args.point_id)
        binding = (
            repository.run(
                lambda tx: tx.get("deviceBindings", point["active_binding_id"])
            )
            if point["active_binding_id"]
            else None
        )
        if not binding:
            raise RuntimeError("Assign a LOCAL_TEST_ONLY device to this point first.")
        if args.file:
            with open(args.file, encoding="utf-8") as source:
                for line in source:
                    if len(line) > 4096:
                        raise ValueError("Observation line exceeds 4096 characters")
                    ingest(Observation.model_validate_json(line))
            return
        energy_epoch = binding["energy_epoch"]
        epoch = repository.run(lambda tx: tx.get("energyEpochs", energy_epoch))
        previous = (
            repository.run(
                lambda tx: tx.get("energyCheckpoints", epoch["last_checkpoint_id"])
            )
            if epoch
            else None
        )
        if args.scenario == "replacement":
            if not args.replacement_device_id:
                parser.error("replacement requires --replacement-device-id")
            print("Explicit local replacement: closing old binding; history retained.")
            point = management.bind_device(
                actor, point["id"], args.replacement_device_id, point["version"]
            )
            binding = repository.run(
                lambda tx: tx.get("deviceBindings", point["active_binding_id"])
            )
            assert binding
            previous = None
        rows = fixtures(
            "normal" if args.scenario == "replacement" else args.scenario,
            device_id=binding["device_id"],
            point_id=point["id"],
            binding_id=binding["id"],
            start=datetime.now(UTC),
            interval_seconds=args.interval_seconds,
            count=args.count,
            sequence_start=previous["sequence"] + 1 if previous else 0,
            baseline_kwh=str(Decimal(previous["cumulative_kwh"]))
            if previous
            else args.baseline_kwh,
        )
        print(
            "LOCAL_SIMULATOR synthetic observations; no physical measurement or supply control."
        )
        for row in rows:
            at = datetime.fromisoformat(str(row["measured_at"]))
            delay = (at - datetime.now(UTC)).total_seconds()
            # Offline/order scenarios retain original timestamps; no invented continuity.
            while delay > 0:
                time.sleep(min(delay, 1))
                delay = (at - datetime.now(UTC)).total_seconds()
            if identity.current_role(args.owner_uid) != Role.OWNER:
                raise RuntimeError("Operator target no longer has OWNER role.")
            try:
                ingest(Observation.model_validate(row))
            except ValidationError:
                print(
                    json.dumps(
                        {
                            "quality": "REJECTED",
                            "reason": "INVALID_FORMAT_OR_NUMERIC_VALUE",
                        }
                    )
                )
        if args.scenario == "stops":
            print(
                "Reporting stopped. Freshness will become STALE; supply remains UNKNOWN."
            )
    finally:
        repository.close()
        identity.close()


if __name__ == "__main__":
    main()
