"""Opt-in, emulator-only authenticated device ingestion.

An authenticated device never supplies its own owner, point or device identity.
Transactions revalidate credentials and the current binding on each event.
"""

import hashlib
import hmac
import json
import re
import secrets
from collections.abc import Callable
from datetime import UTC, datetime
from uuid import uuid4

from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.management.ports import ManagementRepository, Record, UnitOfWork
from eazy.management.service import ManagementService, digest
from eazy.telemetry.device_models import DeviceBatch, DeviceEvent
from eazy.telemetry.models import Observation
from eazy.telemetry.ports import LatestProjection
from eazy.telemetry.service import TelemetryService


def event_hash(event: DeviceEvent) -> str:
    return digest(json.dumps(event.model_dump(mode="json"), sort_keys=True, separators=(",", ":")))


class DeviceService:
    def __init__(
        self,
        repository: ManagementRepository,
        projection: LatestProjection,
        settings: Settings,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.repository = repository
        self.telemetry = TelemetryService(repository, projection, clock=clock)
        self.management = ManagementService(repository, clock=clock)
        self.settings = settings
        self.clock = clock or (lambda: datetime.now(UTC))

    def enabled(self) -> None:
        if not self.settings.device_ingestion:
            raise AppError("DEVICE_INGESTION_DISABLED", "Device ingestion is disabled.", 404)
        if not self.settings.use_emulators or not self.settings.project_id.startswith("demo-"):
            raise AppError("DEVICE_INGESTION_DISABLED", "Device ingestion is unavailable.", 404)

    def operator(self, actor: Principal) -> None:
        self.enabled()
        allowed = set(
            filter(None, (uid.strip() for uid in self.settings.device_operator_uids.split(",")))
        )
        if actor.role != Role.OWNER or actor.uid not in allowed:
            raise AppError("FORBIDDEN", "Device operator authorization is required.", 403)
        now = int(self.clock().timestamp())
        if (
            type(actor.auth_time) is not int
            or not 0 <= now - actor.auth_time <= self.settings.recent_auth_seconds
        ):
            raise AppError("RECENT_AUTH_REQUIRED", "Recent authentication is required.", 403)

    def issue(self, actor: Principal, device_id: str) -> Record:
        self.operator(actor)
        secret = secrets.token_urlsafe(32)
        token = device_id + "." + secret
        identifier = uuid4().hex
        now = self.clock().astimezone(UTC).isoformat()

        def apply(tx: UnitOfWork) -> Record:
            device = self.management.authorized(tx, actor, "device", device_id)
            binding_id = device.get("active_binding_id")
            binding = tx.get("deviceBindings", binding_id) if binding_id else None
            point = tx.get("monitoringPoints", binding["monitoring_point_id"]) if binding else None
            if (
                device.get("provisioning_status") != "LOCAL_TEST_ONLY"
                or not binding
                or not point
                or binding["status"] != "ACTIVE"
                or binding["device_id"] != device_id
                or binding["owner_uid"] != actor.uid
                or point["owner_uid"] != actor.uid
                or point["active_binding_id"] != binding_id
            ):
                raise AppError("INVALID_ACTIVE_BINDING", "Bind the local device first.", 409)
            previous = tx.get("deviceCredentials", device_id)
            tx.put(
                "deviceCredentials",
                device_id,
                {
                    "id": device_id,
                    "device_id": device_id,
                    "owner_uid": actor.uid,
                    "token_sha256": digest(token),
                    "status": "ACTIVE",
                    "version": previous["version"] + 1 if previous else 1,
                    "updated_at": now,
                },
            )
            tx.create(
                "deviceCredentialEvents",
                identifier,
                {
                    "id": identifier,
                    "device_id": device_id,
                    "actor_uid": actor.uid,
                    "kind": "ISSUED" if previous is None else "ROTATED",
                    "created_at": now,
                },
            )
            return {"device_id": device_id, "credential": token, "status": "ACTIVE"}

        return self.repository.run(apply)

    def revoke(self, actor: Principal, device_id: str) -> Record:
        self.operator(actor)
        identifier = uuid4().hex
        now = self.clock().astimezone(UTC).isoformat()

        def apply(tx: UnitOfWork) -> Record:
            self.management.authorized(tx, actor, "device", device_id)
            existing = tx.get("deviceCredentials", device_id)
            if not existing:
                raise AppError("NOT_FOUND", "Device credential not found.", 404)
            if existing["status"] == "REVOKED":
                return {"device_id": device_id, "status": "REVOKED"}
            tx.put(
                "deviceCredentials",
                device_id,
                {
                    **existing,
                    "status": "REVOKED",
                    "version": existing["version"] + 1,
                    "updated_at": now,
                },
            )
            tx.create(
                "deviceCredentialEvents",
                identifier,
                {
                    "id": identifier,
                    "device_id": device_id,
                    "actor_uid": actor.uid,
                    "kind": "REVOKED",
                    "created_at": now,
                },
            )
            return {"device_id": device_id, "status": "REVOKED"}

        return self.repository.run(apply)

    @staticmethod
    def parse_token(token: str) -> tuple[str, str]:
        device_id, sep, secret = token.partition(".")
        if (
            not sep
            or not re.fullmatch(r"(?:[a-f0-9]{32}|[a-f0-9]{64})", device_id)
            or not 32 <= len(secret) <= 128
        ):
            raise AppError("INVALID_DEVICE_CREDENTIAL", "Device authentication failed.", 401)
        return device_id, digest(token)

    @staticmethod
    def guard(
        tx: UnitOfWork, device_id: str, token_hash: str, binding_id: str, epoch: str
    ) -> Record:
        credential = tx.get("deviceCredentials", device_id)
        if (
            not credential
            or not hmac.compare_digest(str(credential.get("token_sha256", "")), token_hash)
            or credential.get("status") != "ACTIVE"
        ):
            raise AppError("INVALID_DEVICE_CREDENTIAL", "Device authentication failed.", 401)
        device = tx.get("devices", device_id)
        binding = tx.get("deviceBindings", binding_id)
        point = tx.get("monitoringPoints", binding["monitoring_point_id"]) if binding else None
        if (
            not device
            or not binding
            or not point
            or device.get("provisioning_status") != "LOCAL_TEST_ONLY"
            or device.get("owner_uid") != credential.get("owner_uid")
            or binding.get("status") != "ACTIVE"
            or binding.get("device_id") != device_id
            or binding.get("energy_epoch") != epoch
            or binding.get("owner_uid") != device.get("owner_uid")
            or binding.get("property_id") != point.get("property_id")
            or binding.get("monitoring_point_id") != point.get("id")
            or device.get("active_binding_id") != binding_id
            or point.get("active_binding_id") != binding_id
        ):
            raise AppError("INVALID_ACTIVE_BINDING", "Device binding is not active.", 409)
        return {"device": device, "point": point, "binding": binding}

    def ingest(self, token: str, batch: DeviceBatch) -> Record:
        self.enabled()
        device_id, token_hash = self.parse_token(token)
        # Preflight resolves the point from trusted binding state, never the request body.
        context = self.repository.run(
            lambda tx: self.guard(tx, device_id, token_hash, batch.binding_id, batch.energy_epoch)
        )
        owner = Principal(context["device"]["owner_uid"], Role.OWNER)
        outcomes = []
        for event in batch.events:
            signature = event_hash(event)
            if event.sensor_status == "VALID":
                assert event.measurements is not None
                assert event.measured_at is not None
                data = event.measurements.model_dump(mode="json")
                obs = Observation.model_validate(
                    {
                        "device_id": device_id,
                        "monitoring_point_id": context["point"]["id"],
                        "binding_id": batch.binding_id,
                        "energy_epoch": batch.energy_epoch,
                        "sequence": event.sequence,
                        "measured_at": event.measured_at,
                        "voltage_v": data["voltage_v"],
                        "current_a": data["current_a"],
                        "power_w": data["power_w"],
                        "cumulative_kwh": data["cumulative_kwh"],
                    }
                )
                outcome = self.telemetry.ingest_local(
                    owner,
                    obs,
                    device_auth=(token_hash, signature),
                    device_extra={
                        "frequency_hz": data["frequency_hz"],
                        "power_factor": data["power_factor"],
                        "clock_status": event.clock_status,
                        "uptime_ms": event.uptime_ms,
                        "sensor_status": event.sensor_status,
                    },
                )
            else:
                outcome = self.status(
                    device_id, token_hash, batch.binding_id, batch.energy_epoch, event, signature
                )
            outcomes.append({"sequence": event.sequence, **outcome})
            if outcome["quality"] not in {"ACCEPTED", "DUPLICATE"}:
                break
        return {"device_id": device_id, "results": outcomes}

    def status(
        self,
        device_id: str,
        token_hash: str,
        binding_id: str,
        epoch: str,
        event: DeviceEvent,
        signature: str,
    ) -> Record:
        key = digest(f"{device_id}:{epoch}:{event.sequence}")
        now = self.clock().astimezone(UTC).isoformat()

        def apply(tx: UnitOfWork) -> Record:
            context = self.guard(tx, device_id, token_hash, binding_id, epoch)
            existing = tx.get("deviceEventReceipts", key)
            if existing:
                return (
                    {"quality": "DUPLICATE", "reading_id": key}
                    if existing["payload_digest"] == signature
                    else {
                        "quality": "QUARANTINED",
                        "reason": "CONFLICTING_REPLAY",
                        "reading_id": key,
                    }
                )
            # Status timestamps receive the same binding/future/retention guard
            # as measurements, but RTC_INVALID diagnostics may have no timestamp.
            if event.measured_at is not None:
                at = datetime.fromisoformat(event.measured_at).astimezone(UTC)
                bound_at = datetime.fromisoformat(context["binding"]["valid_from"])
                if at > self.clock().astimezone(UTC):
                    return {
                        "quality": "REJECTED",
                        "reason": "FUTURE_TIMESTAMP",
                        "reading_id": key,
                    }
                if at < bound_at:
                    return {
                        "quality": "REJECTED",
                        "reason": "BEFORE_BINDING",
                        "reading_id": key,
                    }
                if (self.clock().astimezone(UTC) - at).days > 90:
                    return {"quality": "REJECTED", "reason": "TOO_OLD", "reading_id": key}
            cursor = tx.get("deviceIngestCursors", binding_id)
            if cursor and event.sequence <= cursor["sequence"]:
                return {"quality": "REJECTED", "reason": "OUT_OF_ORDER_SEQUENCE", "reading_id": key}
            # A state event must never create an accepted energy checkpoint or a zero reading.
            record = {
                "id": key,
                "device_id": device_id,
                "monitoring_point_id": context["point"]["id"],
                "binding_id": binding_id,
                "energy_epoch": epoch,
                "sequence": event.sequence,
                "measured_at": event.measured_at,
                "received_at": now,
                "clock_status": event.clock_status,
                "sensor_status": event.sensor_status,
                "uptime_ms": event.uptime_ms,
                "measurements": None,
                "provenance": "DEVICE_LAN",
                "payload_digest": signature,
            }
            tx.create("deviceStatusEvents", key, record)
            tx.create(
                "deviceEventReceipts",
                key,
                {"id": key, "payload_digest": signature, "quality": "ACCEPTED"},
            )
            tx.put(
                "deviceIngestCursors",
                binding_id,
                {
                    "id": binding_id,
                    "sequence": event.sequence,
                    "last_event_id": key,
                },
            )
            tx.put("deviceLatestStatus", binding_id, record)
            return {"quality": "ACCEPTED", "reading_id": key}

        return self.repository.run(apply)
