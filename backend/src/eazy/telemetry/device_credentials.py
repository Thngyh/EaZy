"""Operator-issued, per-binding device credentials for the emulator pilot."""

import re
import secrets
from dataclasses import dataclass
from datetime import datetime
from typing import Self

from pydantic import SecretStr

from eazy.domain import AppError, Principal
from eazy.management.ports import Record, UnitOfWork
from eazy.management.service import ManagementService, digest
from eazy.telemetry.sources import PZEM_PILOT, binding_origin, binding_source
from eazy.telemetry.validation import binding_matches

CREDENTIALS = "deviceTelemetryCredentials"
TOKEN = re.compile(r"eazy_dt1\.([a-f0-9]{32}|[a-f0-9]{64})\.[A-Za-z0-9_-]{43}")


def denied() -> AppError:
    return AppError("DEVICE_AUTH_REQUIRED", "A current device credential is required.", 401)


def invalid_binding() -> AppError:
    return AppError("INVALID_ACTIVE_BINDING", "Device binding or energy epoch changed.", 409)


@dataclass(frozen=True, repr=False)
class DeviceCredential:
    device_id: str
    verifier: str

    @classmethod
    def parse(cls, token: str) -> Self:
        match = TOKEN.fullmatch(token)
        if not match:
            raise denied()
        return cls(match[1], digest(token))


def active_binding(tx: UnitOfWork, device_id: str, binding_id: str, epoch: str) -> Record:
    # v4-A projections and the stream cursor are partitioned by binding.
    # A reset or meter replacement needs a fresh binding and epoch.
    if epoch != binding_id:
        raise invalid_binding()
    device = tx.get("devices", device_id)
    binding = tx.get("deviceBindings", binding_id)
    if not binding or binding.get("device_id") != device_id:
        raise invalid_binding()
    point = tx.get("monitoringPoints", binding["monitoring_point_id"])
    if not binding_matches(device, binding, point, device_id, epoch):
        raise invalid_binding()
    prop = tx.get("properties", binding["property_id"])
    if not prop or prop["owner_uid"] != binding["owner_uid"]:
        raise invalid_binding()
    return binding


def authenticate(tx: UnitOfWork, credential: DeviceCredential) -> Record:
    current = tx.get(CREDENTIALS, credential.device_id)
    if (
        not current
        or current["revoked_at"] is not None
        or not secrets.compare_digest(current["verifier"], credential.verifier)
    ):
        raise denied()
    return current


def authorize(tx: UnitOfWork, credential: DeviceCredential, binding_id: str, epoch: str) -> Record:
    current = authenticate(tx, credential)
    if (current["binding_id"], current["energy_epoch"]) != (binding_id, epoch):
        raise invalid_binding()
    binding = active_binding(tx, credential.device_id, binding_id, epoch)
    if binding_source(binding) != PZEM_PILOT:
        raise invalid_binding()
    return binding


def issue(
    management: ManagementService,
    owner: Principal,
    device_id: str,
    binding_id: str,
    epoch: str,
    *,
    synthetic: bool = False,
) -> SecretStr:
    management.owner(owner)
    token = f"eazy_dt1.{device_id}.{secrets.token_urlsafe(32)}"
    verifier = digest(token)

    def provision(tx: UnitOfWork, now: str, _operation: str) -> Record:
        management.authorized(tx, owner, "device", device_id)
        binding = active_binding(tx, device_id, binding_id, epoch)
        # The same epoch can never transition from simulator evidence to physical evidence.
        if tx.get("energyEpochs", epoch):
            raise AppError("PILOT_REQUIRES_NEW_BINDING", "Create a fresh test binding.", 409)
        origin = "SYNTHETIC_TEST" if synthetic else "UNVERIFIED_DEVICE"
        if binding_source(binding) == PZEM_PILOT and binding_origin(binding) != origin:
            raise AppError(
                "PILOT_ORIGIN_IMMUTABLE",
                "Use a fresh binding for a different evidence origin.",
                409,
            )
        tx.put(
            "deviceBindings",
            binding_id,
            {**binding, "telemetry_source": PZEM_PILOT, "telemetry_origin": origin},
        )
        tx.put(
            CREDENTIALS,
            device_id,
            {
                "id": device_id,
                "binding_id": binding_id,
                "energy_epoch": epoch,
                "verifier": verifier,
                "issued_at": now,
                "revoked_at": None,
            },
        )

        return {"id": device_id, "property_id": binding["property_id"]}

    management.run(owner, "DEVICE_PILOT_CREDENTIAL_ISSUED", provision)
    return SecretStr(token)


def revoke(management: ManagementService, owner: Principal, device_id: str) -> bool:
    management.owner(owner)

    def remove(tx: UnitOfWork, now: str, _operation: str) -> Record:
        management.authorized(tx, owner, "device", device_id)
        current = tx.get(CREDENTIALS, device_id)
        if not current or current["revoked_at"] is not None:
            return {"id": device_id, "revoked": False}
        tx.put(CREDENTIALS, device_id, {**current, "verifier": None, "revoked_at": now})
        return {"id": device_id, "revoked": True}

    return management.run(owner, "DEVICE_PILOT_CREDENTIAL_REVOKED", remove)["revoked"] is True


def limit_requests(tx: UnitOfWork, device_id: str, now: datetime) -> None:
    window = int(now.timestamp()) // 60
    current = tx.get("deviceTelemetryLimits", device_id)
    if current:
        window = max(window, current["window"])
    count = current["count"] if current and current["window"] == window else 0
    if count >= 24:
        raise AppError("DEVICE_RATE_LIMITED", "Device request limit reached.", 429, True)
    tx.put(
        "deviceTelemetryLimits", device_id, {"id": device_id, "window": window, "count": count + 1}
    )
