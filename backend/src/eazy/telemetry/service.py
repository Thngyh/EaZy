"""Durable acceptance, aggregation and recoverable live projection coordination."""

import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from eazy.domain import AppError, Principal
from eazy.management.contention import run_contended
from eazy.management.ports import ManagementRepository, Record, UnitOfWork
from eazy.management.service import ManagementService, digest
from eazy.telemetry.aggregation import aggregate_key, bounds
from eazy.telemetry.evidence import accept_reading, record_issue
from eazy.telemetry.models import Interval, Observation
from eazy.telemetry.ports import LatestProjection
from eazy.telemetry.sources import (
    LOCAL_SIMULATOR,
    PZEM_PILOT,
    Source,
    aggregate_collection,
    binding_origin,
    binding_source,
    epoch_collection,
)
from eazy.telemetry.validation import FRESH_SECONDS, binding_matches, validate_continuity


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

    def ingest_local(self, operator_owner: Principal, observation: Observation) -> Record:
        """Accept simulator evidence from the local operator CLI."""
        self.management.owner(operator_owner)
        # Revalidate even when a caller supplies a constructed Pydantic model.
        reading = Observation.model_validate(observation.model_dump(mode="json"))
        payload = reading.model_dump(mode="json")
        payload_digest = digest(json.dumps(payload, sort_keys=True, separators=(",", ":")))
        key = digest(f"{reading.device_id}:{reading.energy_epoch}:{reading.sequence}")
        now = self.clock().astimezone(UTC)

        def accept(tx: UnitOfWork) -> Record:
            point = self.management.authorized(
                tx, operator_owner, "monitoring_point", reading.monitoring_point_id
            )
            device = tx.get("devices", reading.device_id)
            binding = tx.get("deviceBindings", reading.binding_id)
            epoch = tx.get("energyEpochs", reading.energy_epoch)
            previous = tx.get("energyCheckpoints", epoch["last_checkpoint_id"]) if epoch else None
            receipt = tx.get("energyCheckpoints", key)

            def reject(reason: str, quarantine: bool = False) -> Record:
                return record_issue(
                    tx,
                    {**payload, "measured_at": reading.measured_at.isoformat()},
                    key,
                    payload_digest,
                    now,
                    LOCAL_SIMULATOR,
                    epoch,
                    reason,
                    quarantine,
                )

            if (
                not binding
                or not binding_matches(
                    device, binding, point, reading.device_id, reading.energy_epoch
                )
                or binding_source(binding) != LOCAL_SIMULATOR
            ):
                return reject("INVALID_ACTIVE_BINDING")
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
            return accept_reading(
                tx,
                reading,
                key,
                payload_digest,
                now,
                LOCAL_SIMULATOR,
                epoch,
                previous,
                flags,
                {"data_origin": "SIMULATED"},
            )

        result = run_contended(self.repository, accept)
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
            source = binding_source(binding)
            epoch = tx.get(epoch_collection(source), binding["energy_epoch"]) if binding else None
            state = tx.get("telemetryProjections", bid) if bid else None
            stream = tx.get("deviceTelemetryStreams", bid) if bid and source == PZEM_PILOT else None
            return {
                "point": point,
                "device": device,
                "epoch": epoch,
                "state": state,
                "source": source,
                "data_origin": binding_origin(binding),
                "stream": stream,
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
            "latest_event": data["stream"]["latest_event"] if data["stream"] else None,
            "provenance": data["source"],
            "data_origin": data["data_origin"],
            "simulation": data["source"] == LOCAL_SIMULATOR,
            "freshness": "UNKNOWN" if age is None else "FRESH" if age <= FRESH_SECONDS else "STALE",
            "age_seconds": age,
            "quality": "QUARANTINED"
            if data["epoch"] and data["epoch"]["blocked"]
            else "ACCEPTED"
            if reading
            else "UNKNOWN",
            "projection_status": projection_status,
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
        source: Source | None = None,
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
            point = self.management.authorized(tx, actor, "monitoring_point", point_id)
            bid = point["active_binding_id"]
            active_source = source or binding_source(tx.get("deviceBindings", bid) if bid else None)
            at = current
            items = []
            # Each page reads at most limit bins, including absent UNKNOWN bins.
            for _ in range(limit):
                if at >= until:
                    break
                item = tx.get(
                    aggregate_collection(active_source), aggregate_key(point_id, interval, at)
                )
                if item:
                    items.append(item)
                at = bounds(at, interval)[1]
            quarantined = tx.find(
                epoch_collection(active_source),
                {"monitoring_point_id": point_id, "blocked": True},
                limit=1,
            )
            origins = {row.get("data_origin", "UNVERIFIED_DEVICE") for row in items}
            origin = (
                "SIMULATED"
                if active_source == LOCAL_SIMULATOR
                else next(iter(origins))
                if len(origins) == 1
                else "MIXED_UNVERIFIED"
                if origins
                else "UNVERIFIED_DEVICE"
            )
            return {
                "monitoring_point_id": point_id,
                "interval": interval,
                "provenance": active_source,
                "data_origin": origin,
                "simulation": active_source == LOCAL_SIMULATOR,
                "has_quarantined_epochs": bool(quarantined),
                "items": items,
                "next_cursor": at.isoformat() if at < until else None,
            }

        return self.repository.run(read)
