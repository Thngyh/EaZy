"""Explicit operator-owned synthetic meter for one authorized Staging property."""

import argparse
import json
import os
import time
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from eazy.cloud import (
    CloudFirestoreRepository,
    CloudIdentityAdapter,
    CloudRtdbProjection,
    CloudRuntime,
)
from eazy.config import Settings
from eazy.demonstrations.supply import SupplyPolicy
from eazy.domain import Principal, Role
from eazy.management.service import ManagementService
from eazy.telemetry.models import Observation
from eazy.telemetry.service import TelemetryService
from eazy.telemetry.sources import LOCAL_SIMULATOR, binding_source


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner-uid", required=True)
    parser.add_argument("--property-id", required=True)
    parser.add_argument("--minutes", default=120, type=int)
    parser.add_argument("--power-w", default=600, type=int)
    args = parser.parse_args()
    if not 1 <= args.minutes <= 480 or not 1 <= args.power_w <= 48000:
        parser.error("Use a bounded simulation test session")
    settings = Settings(_env_file=None)
    if (
        not settings.spark_local
        or not settings.simulation_profile
        or settings.runtime_service_account != os.environ.get("EAZY_SPARK_JOBS_SERVICE_ACCOUNT")
    ):
        raise SystemExit("Use the explicit staging jobs identity")
    runtime = CloudRuntime(settings)
    identity = CloudIdentityAdapter(settings, runtime)
    repository = CloudFirestoreRepository(settings, runtime)
    try:
        if identity.current_role(args.owner_uid) != Role.OWNER:
            raise ValueError("Select a current Staging Owner")
        actor = Principal(args.owner_uid, Role.OWNER)
        management = ManagementService(repository)
        prop = repository.run(lambda tx: management.property(tx, actor, args.property_id))
        point = repository.run(lambda tx: management.effective_point(tx, actor, args.property_id))
        if not point.get("active_binding_id"):
            meter = management.provision_local_device(actor, "Staging synthetic meter", uuid4().hex)
            point = management.bind_device(actor, point["id"], meter["id"], point["version"])
        binding = repository.run(lambda tx: tx.get("deviceBindings", point["active_binding_id"]))
        if not binding or binding_source(binding) != LOCAL_SIMULATOR:
            raise ValueError("Only a Staging synthetic meter can be simulated")
        telemetry = TelemetryService(repository, CloudRtdbProjection(settings, runtime))
        latest = telemetry.live(actor, point["id"])["latest"]
        seq = latest["sequence"] if latest else -1
        energy = Decimal(latest["cumulative_kwh"]) if latest else Decimal("100")
        previous_at = datetime.now(UTC)
        supply = SupplyPolicy(repository, settings)
        prepaid = prop["billing_mode"] == "PREPAID"
        start = time.monotonic()
        while time.monotonic() - start < args.minutes * 60:
            if identity.current_role(actor.uid) != Role.OWNER:
                break
            on = not prepaid or supply.view(actor, prop["id"])["simulated_confirmed_supply"] == "ON"
            now = datetime.now(UTC)
            seconds = Decimal(str((now - previous_at).total_seconds()))
            if on and seq >= 0:
                energy += seconds * Decimal(args.power_w) / Decimal(3600000)
            seq += 1
            reading = Observation.model_validate(
                {
                    "device_id": binding["device_id"],
                    "monitoring_point_id": point["id"],
                    "binding_id": binding["id"],
                    "energy_epoch": binding["energy_epoch"],
                    "sequence": seq,
                    "measured_at": now.isoformat(),
                    "voltage_v": "240" if on else "0",
                    "current_a": str((Decimal(args.power_w) / 240).quantize(Decimal(".000001")))
                    if on
                    else "0",
                    "power_w": str(args.power_w) if on else "0",
                    "cumulative_kwh": str(energy.quantize(Decimal(".000001"))),
                }
            )
            accepted = telemetry.ingest_local(actor, reading)
            if accepted["quality"] != "ACCEPTED":
                raise RuntimeError("The synthetic reading did not pass acceptance")
            print(
                json.dumps(
                    {
                        "sequence": seq,
                        "simulation": True,
                        "power_w": args.power_w if on else 0,
                        "physical": "UNKNOWN",
                    }
                ),
                flush=True,
            )
            previous_at = now
            time.sleep(60)
    finally:
        repository.close()
        identity.close()
        runtime.close()


if __name__ == "__main__":
    main()
