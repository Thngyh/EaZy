"""Shared Stage 3 persistence for validated readings and rejected evidence."""

from datetime import datetime, timedelta
from decimal import Decimal, localcontext

from eazy.management.ports import Record, UnitOfWork
from eazy.management.service import digest
from eazy.telemetry.aggregation import apply_checkpoint
from eazy.telemetry.models import Observation
from eazy.telemetry.sources import PZEM_PILOT, Source, epoch_collection


def record_issue(
    tx: UnitOfWork,
    event: Record,
    key: str,
    payload_digest: str,
    now: datetime,
    source: Source,
    epoch: Record | None,
    reason: str,
    quarantine: bool = False,
) -> Record:
    event_id = digest(key + ":" + payload_digest + ":" + reason)
    evidence = {
        "id": event_id,
        "reading_id": key,
        "payload_digest": payload_digest,
        "monitoring_point_id": event["monitoring_point_id"],
        "device_id": event["device_id"],
        "binding_id": event["binding_id"],
        "energy_epoch": event["energy_epoch"],
        "sequence": event["sequence"],
        "measured_at": event["measured_at"],
        "received_at": now.isoformat(),
        "quality": "QUARANTINED" if quarantine else "REJECTED",
        "reason": reason,
        "provenance": source,
    }
    if source == PZEM_PILOT:
        evidence["billing_eligible"] = False
    # Stable event ID makes repeated failures bounded/idempotent.
    if not tx.get("telemetryIssues", event_id):
        tx.put("telemetryIssues", event_id, evidence)
    if reason == "COUNTER_DECREASE" and epoch:
        tx.put(
            epoch_collection(source),
            event["energy_epoch"],
            {
                **epoch,
                "blocked": True,
                "blocked_reason": reason,
                "blocked_at": now.isoformat(),
            },
        )
    return {"quality": evidence["quality"], "reason": reason, "reading_id": key}


def accept_reading(
    tx: UnitOfWork,
    reading: Observation,
    key: str,
    payload_digest: str,
    now: datetime,
    source: Source,
    epoch: Record | None,
    previous: Record | None,
    flags: list[str],
    metadata: Record,
) -> Record:
    accepted = {
        **reading.model_dump(mode="json"),
        **metadata,
        "id": key,
        "received_at": now.isoformat(),
        "quality": "ACCEPTED",
        "flags": flags,
        "provenance": source,
        "measured_at": reading.measured_at.isoformat(),
        "payload_digest": payload_digest,
        "detail_retention_eligible_at": (now + timedelta(days=90)).isoformat(),
    }
    with localcontext() as context:
        context.prec = 50
        delta = reading.cumulative_kwh - Decimal(previous["cumulative_kwh"]) if previous else None
        checkpoint = {
            field: accepted[field]
            for field in (
                "id",
                "monitoring_point_id",
                "device_id",
                "binding_id",
                "energy_epoch",
                "sequence",
                "measured_at",
                "received_at",
                "cumulative_kwh",
                "payload_digest",
                "quality",
                "flags",
                "provenance",
                "data_origin",
            )
        }
        checkpoint.update(
            {
                "previous_checkpoint_id": previous["id"] if previous else None,
                "delta_kwh": str(delta) if delta is not None else None,
                "allocations": apply_checkpoint(
                    tx, {**checkpoint, "delta_kwh": str(delta)}, previous
                ),
            }
        )
    if source == PZEM_PILOT:
        checkpoint["billing_eligible"] = False
    tx.put("acceptedReadings", key, accepted)
    tx.put("energyCheckpoints", key, checkpoint)
    tx.put(
        epoch_collection(source),
        reading.energy_epoch,
        {
            "id": reading.energy_epoch,
            "monitoring_point_id": reading.monitoring_point_id,
            "last_checkpoint_id": key,
            "baseline_checkpoint_id": (epoch["baseline_checkpoint_id"] if epoch else key),
            "blocked": False,
            "provenance": source,
        },
    )
    tx.put(
        "telemetryProjections",
        reading.binding_id,
        {
            "id": reading.binding_id,
            "monitoring_point_id": reading.monitoring_point_id,
            "reading": accepted,
            "status": "PENDING",
        },
    )
    return {"quality": "ACCEPTED", "reading_id": key, "delta_kwh": checkpoint["delta_kwh"]}
