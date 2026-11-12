"""Durable acceptance, aggregation and recoverable live projection coordination."""

import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext

from eazy.domain import AppError, Principal
from eazy.management.ports import ManagementRepository, Record, UnitOfWork
from eazy.management.service import ManagementService, digest
from eazy.telemetry.aggregation import aggregate_key, apply_checkpoint, bounds
from eazy.telemetry.models import Interval, Observation
from eazy.telemetry.ports import LatestProjection
from eazy.telemetry.validation import FRESH_SECONDS, validate_continuity


class TelemetryService:
    def __init__(
        self,
        repository: ManagementRepository,
        projection: LatestProjection,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.repository, self.projection = repository, projection
        self.clock = clock or (lambda: datetime.now(UTC))
        self.management = ManagementService(repository)

    def ingest_local(
        self,
        operator_owner: Principal,
        observation: Observation,
        *,
        device_auth: tuple[str, str] | None = None,
        device_extra: Record | None = None,
    ) -> Record:
        """Simulator path remains unchanged; device path revalidates credential in transaction."""
        self.management.owner(operator_owner)
        # Revalidate even when a caller supplies a constructed Pydantic model.
        reading = Observation.model_validate(observation.model_dump(mode="json"))
        payload = reading.model_dump(mode="json")
        payload_digest = (
            device_auth[1]
            if device_auth
            else digest(json.dumps(payload, sort_keys=True, separators=(",", ":")))
        )
        key = digest(f"{reading.device_id}:{reading.energy_epoch}:{reading.sequence}")
        now = self.clock().astimezone(UTC)

        def accept(tx: UnitOfWork) -> Record:
            if device_auth:
                from eazy.telemetry.device_service import DeviceService

                DeviceService.guard(
                    tx, reading.device_id, device_auth[0], reading.binding_id, reading.energy_epoch
                )
                existing_event = tx.get("deviceEventReceipts", key)
                if existing_event:
                    if existing_event["payload_digest"] == payload_digest:
                        return {"quality": "DUPLICATE", "reading_id": key}
                    return {
                        "quality": "QUARANTINED",
                        "reason": "CONFLICTING_REPLAY",
                        "reading_id": key,
                    }
                cursor = tx.get("deviceIngestCursors", reading.binding_id)
                if cursor and reading.sequence <= cursor["sequence"]:
                    return {
                        "quality": "REJECTED",
                        "reason": "OUT_OF_ORDER_SEQUENCE",
                        "reading_id": key,
                    }
            point = self.management.authorized(
                tx, operator_owner, "monitoring_point", reading.monitoring_point_id
            )
            device = tx.get("devices", reading.device_id)
            binding = tx.get("deviceBindings", reading.binding_id)
            epoch = tx.get("energyEpochs", reading.energy_epoch)
            previous = tx.get("energyCheckpoints", epoch["last_checkpoint_id"]) if epoch else None
            receipt = tx.get("energyCheckpoints", key)

            def reject(reason: str, quarantine: bool = False) -> Record:
                event_id = digest(key + ":" + payload_digest + ":" + reason)
                evidence = {
                    "id": event_id,
                    "reading_id": key,
                    "payload_digest": payload_digest,
                    "monitoring_point_id": reading.monitoring_point_id,
                    "device_id": reading.device_id,
                    "binding_id": reading.binding_id,
                    "energy_epoch": reading.energy_epoch,
                    "sequence": reading.sequence,
                    "measured_at": reading.measured_at.isoformat(),
                    "received_at": now.isoformat(),
                    "quality": "QUARANTINED" if quarantine else "REJECTED",
                    "reason": reason,
                    "provenance": "DEVICE_LAN" if device_auth else "LOCAL_SIMULATOR",
                }
                # Stable event ID makes repeated failures bounded/idempotent.
                if not tx.get("telemetryIssues", event_id):
                    tx.put("telemetryIssues", event_id, evidence)
                if reason == "COUNTER_DECREASE" and epoch:
                    tx.put(
                        "energyEpochs",
                        reading.energy_epoch,
                        {
                            **epoch,
                            "blocked": True,
                            "blocked_reason": reason,
                            "blocked_at": now.isoformat(),
                        },
                    )
                return {"quality": evidence["quality"], "reason": reason, "reading_id": key}

            if (
                not device
                or not binding
                or (
                    device["owner_uid"] != point["owner_uid"]
                    or device["provisioning_status"] != "LOCAL_TEST_ONLY"
                    or device["active_binding_id"] != binding["id"]
                    or point["active_binding_id"] != binding["id"]
                    or binding["status"] != "ACTIVE"
                    or binding["owner_uid"] != point["owner_uid"]
                    or binding["property_id"] != point["property_id"]
                    or binding["device_id"] != reading.device_id
                    or binding["monitoring_point_id"] != point["id"]
                    or binding["energy_epoch"] != reading.energy_epoch
                )
            ):
                return reject("INVALID_ACTIVE_BINDING")
            if not device_auth:
                credential = tx.get("deviceCredentials", reading.device_id)
                if credential and credential.get("status") == "ACTIVE":
                    return reject("DEVICE_INGESTION_ACTIVE")
            if receipt and device_auth:
                return reject("CONFLICTING_REPLAY", True)
            if receipt:
                return (
                    {"quality": "DUPLICATE", "reading_id": key}
                    if receipt["payload_digest"] == payload_digest
                    else reject("CONFLICTING_REPLAY", True)
                )
            reason, flags = validate_continuity(
                reading, now, binding, previous, bool(epoch and epoch["blocked"])
            )
            if reason:
                return reject(reason, reason in {"COUNTER_DECREASE", "EPOCH_QUARANTINED"})
            accepted = {
                **payload,
                "id": key,
                "received_at": now.isoformat(),
                "quality": "ACCEPTED",
                "flags": flags,
                "provenance": "DEVICE_LAN" if device_auth else "LOCAL_SIMULATOR",
                "measured_at": reading.measured_at.isoformat(),
                "payload_digest": payload_digest,
                "detail_retention_eligible_at": (now + timedelta(days=90)).isoformat(),
            }
            if device_extra:
                accepted.update(device_extra)
            with localcontext() as context:
                context.prec = 50
                delta = (
                    reading.cumulative_kwh - Decimal(previous["cumulative_kwh"])
                    if previous
                    else None
                )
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
            if device_auth:
                tx.create(
                    "deviceEventReceipts",
                    key,
                    {"id": key, "payload_digest": payload_digest, "quality": "ACCEPTED"},
                )
                tx.put(
                    "deviceIngestCursors",
                    reading.binding_id,
                    {
                        "id": reading.binding_id,
                        "sequence": reading.sequence,
                        "last_event_id": key,
                    },
                )
                tx.put(
                    "deviceLatestStatus",
                    reading.binding_id,
                    {
                        "id": key,
                        "device_id": reading.device_id,
                        "monitoring_point_id": reading.monitoring_point_id,
                        "binding_id": reading.binding_id,
                        "energy_epoch": reading.energy_epoch,
                        "sequence": reading.sequence,
                        "measured_at": reading.measured_at.isoformat(),
                        "received_at": now.isoformat(),
                        "clock_status": "RTC_OK",
                        "sensor_status": "VALID",
                        "measurements": None,
                        "provenance": "DEVICE_LAN",
                        "payload_digest": payload_digest,
                    },
                )
            tx.put("acceptedReadings", key, accepted)
            tx.put("energyCheckpoints", key, checkpoint)
            tx.put(
                "energyEpochs",
                reading.energy_epoch,
                {
                    "id": reading.energy_epoch,
                    "monitoring_point_id": point["id"],
                    "last_checkpoint_id": key,
                    "baseline_checkpoint_id": (epoch["baseline_checkpoint_id"] if epoch else key),
                    "blocked": False,
                },
            )
            tx.put(
                "telemetryProjections",
                reading.binding_id,
                {
                    "id": reading.binding_id,
                    "monitoring_point_id": point["id"],
                    "reading": accepted,
                    "status": "PENDING",
                },
            )
            return {"quality": "ACCEPTED", "reading_id": key, "delta_kwh": checkpoint["delta_kwh"]}

        result = self.repository.run(accept)
        if result["quality"] in {"ACCEPTED", "DUPLICATE"}:
            result["projection_status"] = self.project(reading.binding_id)
        return result

    def project(self, binding_id: str) -> str:
        def intent(tx: UnitOfWork) -> Record | None:
            state = tx.get("telemetryProjections", binding_id)
            if not state or state["status"] != "PENDING":
                return None
            point = tx.get("monitoringPoints", state["monitoring_point_id"])
            if not point or point["active_binding_id"] != binding_id:
                obsolete = {**state, "status": "OBSOLETE"}
                tx.put("telemetryProjections", binding_id, obsolete)
                return obsolete
            return state

        try:
            state = self.repository.run(intent)
        except AppError as error:
            if error.status == 503:
                return "PENDING"
            raise
        if not state:
            return "SYNCED"
        if state["status"] == "OBSOLETE":
            return "OBSOLETE"
        try:
            self.projection.advance(state["reading"])  # External side effect AFTER commit.
        except Exception:
            return "PENDING"  # Durable intent survives failure/restart.

        def acknowledge(tx: UnitOfWork) -> bool:
            current = tx.get("telemetryProjections", binding_id)
            if not current or current["reading"]["id"] != state["reading"]["id"]:
                return False  # A newer durable intent must remain pending.
            if current["status"] == "PENDING":
                tx.put("telemetryProjections", binding_id, {**current, "status": "SYNCED"})
            return current["status"] in {"PENDING", "SYNCED"}

        try:
            return "SYNCED" if self.repository.run(acknowledge) else "PENDING"
        except AppError as error:
            if error.status == 503:
                # Acceptance already committed. A lost acknowledgement is safe to retry.
                return "PENDING"
            raise

    def recover(self, limit: int = 50, after: str | None = None) -> Record:
        if not 1 <= limit <= 50:
            raise ValueError("Recovery batch must be 1–50")
        pending = self.repository.run(
            lambda tx: tx.find(
                "telemetryProjections", {"status": "PENDING"}, limit=limit + 1, after=after
            )
        )
        results = [
            {"binding_id": row["id"], "status": self.project(row["id"])} for row in pending[:limit]
        ]
        return {
            "items": results,
            "next_cursor": pending[limit - 1]["id"] if len(pending) > limit else None,
        }

    def live(self, actor: Principal, point_id: str) -> Record:
        now = self.clock().astimezone(UTC)

        def read(tx: UnitOfWork) -> Record:
            point = self.management.authorized(tx, actor, "monitoring_point", point_id)
            bid = point["active_binding_id"]
            binding = tx.get("deviceBindings", bid) if bid else None
            device = tx.get("devices", binding["device_id"]) if binding else None
            epoch = tx.get("energyEpochs", bid) if bid else None
            state = tx.get("telemetryProjections", bid) if bid else None
            status = tx.get("deviceLatestStatus", bid) if bid else None
            return {
                "point": point,
                "device": device,
                "epoch": epoch,
                "state": state,
                "status": status,
            }

        data = self.repository.run(read)
        point, state = data["point"], data["state"]
        reading = state["reading"] if state else None
        projection_status = "UNKNOWN"
        if reading:
            try:
                projected = self.projection.read(point_id, point["active_binding_id"])
                projection_status = (
                    "SYNCED" if projected and projected["id"] == reading["id"] else "PENDING"
                )
            except Exception:
                projection_status = "UNAVAILABLE"
        age = (
            max(0, int((now - datetime.fromisoformat(reading["measured_at"])).total_seconds()))
            if reading
            else None
        )
        return {
            "monitoring_point_id": point_id,
            "name": point["name"],
            "device_label": data["device"]["name"] if data["device"] else None,
            "active_binding_id": point["active_binding_id"],
            "latest": reading,
            "freshness": "UNKNOWN" if age is None else "FRESH" if age <= FRESH_SECONDS else "STALE",
            "age_seconds": age,
            "quality": "QUARANTINED"
            if data["epoch"] and data["epoch"]["blocked"]
            else "ACCEPTED"
            if reading
            else "UNKNOWN",
            "projection_status": projection_status,
            "sensor_status": data["status"]["sensor_status"] if data["status"] else None,
            "sensor_status_at": (
                data["status"]["measured_at"] or data["status"]["received_at"]
                if data["status"]
                else None
            ),
            "sensor_clock_status": data["status"]["clock_status"] if data["status"] else None,
            "simulation": not reading or reading["provenance"] == "LOCAL_SIMULATOR",
            "server_at": now.isoformat(),
        }

    def usage(
        self,
        actor: Principal,
        point_id: str,
        interval: Interval,
        start: datetime | None,
        end: datetime | None,
        limit: int,
        cursor: datetime | None,
    ) -> Record:
        now = self.clock().astimezone(UTC)
        if any(
            value and (value.tzinfo is None or not 1970 <= value.year <= 9998)
            for value in (start, end, cursor)
        ):
            raise AppError(
                "INVALID_RANGE", "Use timezone-aware timestamps in supported calendar years.", 422
            )
        first = bounds(
            start or now - timedelta(days={"hour": 1, "day": 30, "month": 365}[interval]), interval
        )[0]
        until = end or bounds(now, interval)[1]
        if not 1 <= limit <= 50 or until <= first or until - first > timedelta(days=3660):
            raise AppError("INVALID_RANGE", "Use a positive range of at most ten years.", 422)
        current = cursor or first
        if current < first or current >= until or bounds(current, interval)[0] != current:
            raise AppError(
                "INVALID_CURSOR", "Cursor must identify a calendar bin within this range.", 422
            )

        def read(tx: UnitOfWork) -> Record:
            self.management.authorized(tx, actor, "monitoring_point", point_id)
            at = current
            items = []
            # Each page reads at most limit bins, including absent UNKNOWN bins.
            for _ in range(limit):
                if at >= until:
                    break
                item = tx.get("usageAggregates", aggregate_key(point_id, interval, at))
                if item:
                    items.append(item)
                at = bounds(at, interval)[1]
            quarantined = tx.find(
                "energyEpochs", {"monitoring_point_id": point_id, "blocked": True}, limit=1
            )
            return {
                "monitoring_point_id": point_id,
                "interval": interval,
                "has_quarantined_epochs": bool(quarantined),
                "items": items,
                "next_cursor": at.isoformat() if at < until else None,
            }

        return self.repository.run(read)
