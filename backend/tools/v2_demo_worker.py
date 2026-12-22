"""One local Demo worker for payments, billing, alerts, simulated supply and outbox.

Run only with demo-eazy-local loopback emulators. No cloud fallback, real payment,
physical transport, implicit rate backdating or device eligibility promotion.
"""

import argparse
import json
import time
from datetime import UTC, datetime, timedelta

from eazy.alerts.service import AlertService
from eazy.analysis.service import AnalysisService
from eazy.config import Settings
from eazy.demonstrations.supply import SupplyPolicy
from eazy.domain import AppError, Principal, Role
from eazy.firebase_identity import FirebaseIdentityAdapter
from eazy.management.firestore import FirestoreManagementRepository
from eazy.management.service import ManagementService, digest
from eazy.notifications.events import emit, materialize
from eazy.pricing.billing import DemoBilling, period_id
from eazy.pricing.service import ZONE, month_at
from eazy.telemetry.aggregation import aggregate_key, bounds
from eazy.telemetry.sources import aggregate_collection, binding_source, epoch_collection
from eazy.wallets.demo_verifier import drain_demo_payments
from eazy.wallets.service import WalletService


def meter_events(repository, actor, property_id, clock):
    """Observed reporting state only; assignment never proves connectivity or supply."""

    def observe(tx):
        management = ManagementService(repository, clock=clock)
        point = management.effective_point(tx, actor, property_id)
        bid = point.get("active_binding_id")
        if not bid:
            prior = tx.get("meterNotificationStates", property_id)
            if not prior or prior["status"] != "UNASSIGNED":
                version = (prior["version"] if prior else 0) + 1
                emit(
                    tx,
                    f"meter:{property_id}:{version}",
                    "METER_UNASSIGNED",
                    "No meter connected",
                    clock().isoformat(),
                    property_id=property_id,
                    target="usage",
                    owner_only=True,
                )
                tx.put(
                    "meterNotificationStates",
                    property_id,
                    {
                        "id": property_id,
                        "binding_id": None,
                        "status": "UNASSIGNED",
                        "version": version,
                    },
                )
            return "UNASSIGNED"
        binding = tx.get("deviceBindings", bid)
        epoch = (
            tx.get(epoch_collection(binding_source(binding)), binding["energy_epoch"])
            if binding
            else None
        )
        reading = (
            tx.get("acceptedReadings", epoch["last_checkpoint_id"])
            if epoch and not epoch.get("blocked") and epoch.get("last_checkpoint_id")
            else None
        )
        at = clock()
        fresh = bool(
            reading
            and binding
            and binding.get("status") == "ACTIVE"
            and reading.get("binding_id") == bid
            and reading.get("quality") == "ACCEPTED"
            and 0 <= (at - datetime.fromisoformat(reading["measured_at"])).total_seconds() <= 120
        )
        status = "FRESH" if fresh else "STALE" if reading else "UNKNOWN"
        prior = tx.get("meterNotificationStates", property_id)
        old = prior["status"] if prior and prior["binding_id"] == bid else "UNKNOWN"
        version = (prior["version"] if prior else 0) + 1
        if status == old:
            return status
        if status == "STALE" or (status == "FRESH" and old == "STALE"):
            emit(
                tx,
                f"meter:{property_id}:{version}",
                "METER_OFFLINE" if status == "STALE" else "METER_RECOVERY",
                "Meter reporting is stale; supply state is unknown"
                if status == "STALE"
                else "Meter reporting has resumed",
                at.isoformat(),
                property_id=property_id,
                target="usage",
            )
        tx.put(
            "meterNotificationStates",
            property_id,
            {"id": property_id, "binding_id": bid, "status": status, "version": version},
        )
        return status

    return repository.run(observe)


def tick(repository, settings, resolve_role, verifier, clock=lambda: datetime.now(UTC)):
    wallets = WalletService(repository, settings, clock)
    wallets.guard()
    if settings.project_id != "demo-eazy-local" or settings.is_staging:
        raise ValueError("Only the explicitly isolated Local Demo project is allowed")
    outcomes = []
    try:
        outcomes.append(
            {
                "component": "payments",
                "processed": drain_demo_payments(wallets, verifier, resolve_role),
            }
        )
    except AppError as error:
        outcomes.append({"component": "payments", "blocked": error.code})
    cursor = None
    while True:
        props = repository.run(
            lambda tx, cursor=cursor: tx.find(
                "properties", {"schema_version": 2, "lifecycle": "ACTIVE"}, limit=51, after=cursor
            )
        )
        for prop in props[:50]:
            try:
                owner_role = resolve_role(prop["owner_uid"])
            except AppError as error:
                outcomes.append({"component": "property", "blocked": error.code})
                continue
            if owner_role != Role.OWNER:
                outcomes.append({"component": "property", "blocked": "OWNER_UNAVAILABLE"})
                continue
            actor = Principal(prop["owner_uid"], Role.OWNER)
            if prop["billing_mode"] == "PREPAID":
                try:
                    wallets.run(
                        actor,
                        lambda tx, now, actor=actor, prop=prop: wallets.ensure(
                            tx,
                            actor,
                            now,
                            ManagementService(repository).effective_point(tx, actor, prop["id"]),
                        ),
                    )
                    billing = DemoBilling(repository, settings, clock)
                    previous = repository.run(
                        lambda tx, prop=prop: tx.find(
                            "billingPeriods",
                            {"property_id": prop["id"], "status": "OPEN"},
                            limit=51,
                        )
                    )
                    if len(previous) > 50:
                        raise AppError("BILLING_REVIEW_REQUIRED", "Too many open periods.", 409)
                    current_month = month_at(clock())
                    months = {
                        bill["period_key"]
                        for bill in previous
                        if bill["period_key"] < current_month
                    }
                    previous_date = clock().astimezone(ZONE).replace(day=1) - timedelta(days=1)
                    prior_start, _, prior_month = bounds(previous_date, "month")

                    def unassessed_prior_month(
                        tx, prop=prop, actor=actor, prior_month=prior_month, prior_start=prior_start
                    ):
                        if tx.get("billingPeriods", period_id(prop["id"], prior_month)):
                            return False
                        point = ManagementService(repository).effective_point(tx, actor, prop["id"])
                        binding = (
                            tx.get("deviceBindings", point["active_binding_id"])
                            if point.get("active_binding_id")
                            else None
                        )
                        return bool(
                            binding
                            and tx.get(
                                aggregate_collection(binding_source(binding)),
                                aggregate_key(point["id"], "month", prior_start),
                            )
                        )

                    if repository.run(unassessed_prior_month):
                        months.add(prior_month)
                    for month in sorted(months):
                        try:
                            billing.evaluate(actor, prop["id"], month, close=True)
                        except AppError as error:
                            outcomes.append({"component": "month_close", "blocked": error.code})
                        else:
                            outcomes.append({"component": "month_close", "status": "CLOSED"})
                    billing.evaluate(actor, prop["id"])
                    outcomes.append({"component": "billing", "status": "ASSESSED"})
                except AppError as error:
                    outcomes.append({"component": "billing", "blocked": error.code})
                if settings.control_demo_enabled:
                    try:
                        policy = SupplyPolicy(repository, settings, clock)
                        policy.evaluate(actor, prop["id"])
                        policy.acknowledge_simulated(actor, prop["id"])
                    except AppError as error:
                        outcomes.append({"component": "supply", "blocked": error.code})
            point = prop["monitoring_point_id"]
            try:
                meter_events(repository, actor, prop["id"], clock)
                alerts = AlertService(repository, clock=clock).evaluate(actor, point)
                for event in alerts["created"]:
                    repository.run(
                        lambda tx, event=event, prop=prop: emit(
                            tx,
                            "alert:" + event["id"],
                            event["category"],
                            "Meter reporting needs attention"
                            if event["category"] == "CONNECTIVITY"
                            else "Unusual recorded electricity usage",
                            clock().isoformat(),
                            property_id=prop["id"],
                            target="usage",
                        )
                    )
                if settings.analysis_enabled:
                    analysis = AnalysisService(repository, clock=clock).analyze(
                        actor, point, persist=True
                    )
                    for anomaly in analysis.get("anomalies", [])[:76]:
                        reference = digest(
                            json.dumps(
                                [
                                    point,
                                    analysis["binding_id"],
                                    {k: v for k, v in anomaly.items() if k != "index"},
                                ],
                                sort_keys=True,
                                separators=(",", ":"),
                            )
                        )
                        repository.run(
                            lambda tx, reference=reference, prop=prop: emit(
                                tx,
                                "statistical:" + reference,
                                "STATISTICAL_ANOMALY",
                                "Unusual recorded daily usage; advisory only",
                                clock().isoformat(),
                                property_id=prop["id"],
                                target="usage",
                            )
                        )
            except AppError as error:
                outcomes.append({"component": "analysis_or_alerts", "blocked": error.code})
        if len(props) <= 50:
            break
        cursor = props[49]["id"]
    outcomes.append({"component": "inbox", "created": materialize(repository)})
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true")
    parser.add_argument(
        "--verifier-token-file",
        required=True,
        help="Private ID token for the independently authenticated Local Emulator verifier",
    )
    args = parser.parse_args()
    settings = Settings(_env_file=None)
    # Guard before constructing any SDK client; never load a credential file.
    if (
        settings.environment not in {"development", "test"}
        or not settings.use_emulators
        or not settings.financial_simulation
    ):
        raise SystemExit("Explicit isolated financial simulation is required")
    if settings.project_id != "demo-eazy-local":
        raise SystemExit("Local Demo project required")
    repository = FirestoreManagementRepository(settings)
    identity = FirebaseIdentityAdapter(settings)
    from pathlib import Path

    from eazy.domain import VerifiedIdentity

    try:
        verified = identity.verify(Path(args.verifier_token_file).read_text().strip())
        uid = verified.uid if isinstance(verified, VerifiedIdentity) else verified
        role = identity.current_role(uid)
        if role not in {Role.OWNER, Role.TENANT}:
            raise SystemExit("Verifier role unavailable")
        verifier = Principal(uid, role)
        WalletService(repository, settings).admin(verifier)
        while True:
            started = time.monotonic()
            print(
                json.dumps(
                    {
                        "simulated": True,
                        "physical_control": False,
                        "outcomes": tick(repository, settings, identity.current_role, verifier),
                    }
                ),
                flush=True,
            )
            if args.once:
                return
            while time.monotonic() - started < 60:
                time.sleep(2)
                # Recheck verifier identity/role at each payment drain; no long-lived
                # fabricated Principal or privileged client approval.
                verified = identity.verify(Path(args.verifier_token_file).read_text().strip())
                uid = verified.uid if isinstance(verified, VerifiedIdentity) else verified
                role = identity.current_role(uid)
                if role not in {Role.OWNER, Role.TENANT}:
                    raise SystemExit("Verifier role unavailable")
                verifier = Principal(uid, role)
                processed = drain_demo_payments(
                    WalletService(repository, settings), verifier, identity.current_role
                )
                if processed:
                    print(json.dumps({"component": "payments", "processed": processed}), flush=True)
    finally:
        repository.close()
        identity.close()


if __name__ == "__main__":
    main()
