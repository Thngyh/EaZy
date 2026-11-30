"""Durable per-event receipts and the ordered pilot stream."""

import json
from datetime import UTC, datetime

from eazy.management.ports import Record, UnitOfWork
from eazy.management.service import digest
from eazy.telemetry.device_credentials import DeviceCredential, authorize, limit_requests
from eazy.telemetry.device_models import BatchAck, DeviceBatch, DeviceEvent
from eazy.telemetry.evidence import accept_reading, record_issue
from eazy.telemetry.models import Observation
from eazy.telemetry.service import TelemetryService
from eazy.telemetry.sources import PZEM_PILOT, binding_origin, epoch_collection
from eazy.telemetry.validation import validate_continuity, validate_time


class DeviceTelemetryService:
    def __init__(self, telemetry: TelemetryService) -> None:
        self.telemetry = telemetry
        self.repository = telemetry.repository

    def ingest(self, credential: DeviceCredential, batch: DeviceBatch) -> BatchAck:
        now = self.telemetry.clock().astimezone(UTC)

        def begin(tx: UnitOfWork) -> None:
            authorize(tx, credential, batch.binding_id, batch.energy_epoch)
            limit_requests(tx, credential.device_id, now)

        self.repository.run(begin)
        acks = [self.ingest_event(credential, batch, event, now) for event in batch.events]
        has_reading = any(
            ack["quality"] == "ACCEPTED" or ack.get("original_quality") == "ACCEPTED"
            for ack in acks
        )
        return BatchAck.model_validate(
            {
                "binding_id": batch.binding_id,
                "energy_epoch": batch.energy_epoch,
                "acks": acks,
                "projection_status": self.telemetry.project(batch.binding_id)
                if has_reading
                else "UNKNOWN",
            }
        )

    def ingest_event(
        self, credential: DeviceCredential, batch: DeviceBatch, event: DeviceEvent, now: datetime
    ) -> Record:
        key = digest(f"{credential.device_id}:{batch.energy_epoch}:{event.sequence}")
        payload = event.model_dump(mode="json")
        payload_digest = digest(json.dumps(payload, sort_keys=True, separators=(",", ":")))

        def commit(tx: UnitOfWork) -> Record:
            binding = authorize(tx, credential, batch.binding_id, batch.energy_epoch)
            identity = {
                "monitoring_point_id": binding["monitoring_point_id"],
                "device_id": credential.device_id,
                "binding_id": batch.binding_id,
                "energy_epoch": batch.energy_epoch,
                "sequence": event.sequence,
            }
            snapshot = {
                **identity,
                **payload,
                "id": key,
                "measured_at": event.measured_at.isoformat() if event.measured_at else None,
                "received_at": now.isoformat(),
                "provenance": PZEM_PILOT,
                "data_origin": binding_origin(binding),
                "billing_eligible": False,
            }
            receipt = tx.get("deviceTelemetryReceipts", key)
            if receipt:
                if receipt["payload_digest"] != payload_digest:
                    conflict = record_issue(
                        tx,
                        snapshot,
                        key,
                        payload_digest,
                        now,
                        PZEM_PILOT,
                        None,
                        "CONFLICTING_REPLAY",
                        True,
                    )
                    return {**conflict, "sequence": event.sequence}
                ack: Record = receipt["ack"]
                if ack["quality"] in {"REJECTED", "QUARANTINED"}:
                    return ack
                return {**ack, "quality": "DUPLICATE", "original_quality": ack["quality"]}

            ack = self.accept_event(tx, binding, snapshot, event, payload_digest, now)
            ack = {**ack, "sequence": event.sequence}
            tx.create(
                "deviceTelemetryReceipts",
                key,
                {"id": key, "payload_digest": payload_digest, "ack": ack},
            )
            return ack

        return self.repository.run(commit)

    def accept_event(
        self,
        tx: UnitOfWork,
        binding: Record,
        snapshot: Record,
        event: DeviceEvent,
        payload_digest: str,
        now: datetime,
    ) -> Record:
        key = snapshot["id"]
        stream = tx.get("deviceTelemetryStreams", binding["id"])
        last_at = stream["last_trusted_at"] if stream else None
        at = event.measured_at
        reason = None
        if stream and event.sequence <= stream["latest_event"]["sequence"]:
            reason = "OUT_OF_ORDER_SEQUENCE"
        elif at:
            reason = validate_time(at, now, binding)
            if not reason and last_at and at <= datetime.fromisoformat(last_at):
                reason = "OUT_OF_ORDER_TIMESTAMP"
        if reason:
            return record_issue(tx, snapshot, key, payload_digest, now, PZEM_PILOT, None, reason)

        if at and event.measurements:
            epoch = tx.get(epoch_collection(PZEM_PILOT), binding["energy_epoch"])
            previous = tx.get("energyCheckpoints", epoch["last_checkpoint_id"]) if epoch else None
            reading = Observation.model_validate(
                {
                    **{
                        field: snapshot[field]
                        for field in (
                            "device_id",
                            "monitoring_point_id",
                            "binding_id",
                            "energy_epoch",
                            "sequence",
                        )
                    },
                    "measured_at": at,
                    **event.measurements.model_dump(
                        mode="json", exclude={"frequency_hz", "power_factor"}
                    ),
                }
            )
            reason, flags = validate_continuity(
                reading, now, binding, previous, bool(epoch and epoch["blocked"])
            )
            if reason:
                return record_issue(
                    tx,
                    snapshot,
                    key,
                    payload_digest,
                    now,
                    PZEM_PILOT,
                    epoch,
                    reason,
                    reason in {"COUNTER_DECREASE", "EPOCH_QUARANTINED"},
                )
            ack = accept_reading(
                tx,
                reading,
                key,
                payload_digest,
                now,
                PZEM_PILOT,
                epoch,
                previous,
                flags,
                {
                    "frequency_hz": snapshot["measurements"]["frequency_hz"],
                    "power_factor": snapshot["measurements"]["power_factor"],
                    "billing_eligible": False,
                    "data_origin": snapshot["data_origin"],
                },
            )
        else:
            ack = {
                "quality": "STATUS_RECORDED" if at else "CLOCK_UNTRUSTED",
                "reading_id": key,
            }
            tx.create("deviceTelemetryEvents", key, {**snapshot, "quality": ack["quality"]})

        summary = {field: value for field, value in snapshot.items() if field != "measurements"}
        tx.put(
            "deviceTelemetryStreams",
            binding["id"],
            {
                "id": binding["id"],
                "last_trusted_at": snapshot["measured_at"] if at else last_at,
                "latest_event": {**summary, "quality": ack["quality"]},
            },
        )
        return ack
