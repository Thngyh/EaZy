"""Finite SYNTHETIC TEST client for the existing isolated v4-A HTTPS contract.

No Firebase/cloud provisioning, commands, payments, or TLS bypass. A private
operator issues a synthetic binding credential separately. Queue files contain
only synthetic telemetry and ACKs, never credentials. Resume sends original
capture timestamps/sequences; failed uploads never advance the cursor.
"""

import argparse
import getpass
import hashlib
import json
import os
import ssl
import sys
import tempfile
import time
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Literal, cast
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import httpx
from eazy.config import Settings
from eazy.domain import AppError
from eazy.telemetry.device_credentials import DeviceCredential
from eazy.telemetry.device_models import BatchAck, DeviceAck, DeviceBatch
from eazy.telemetry.device_transport import pilot_address
from pydantic import BaseModel, ConfigDict, SecretStr, field_serializer, model_validator

ZONE = ZoneInfo("Asia/Kuala_Lumpur")
TERMINAL = {
    "ACCEPTED",
    "STATUS_RECORDED",
    "CLOCK_UNTRUSTED",
    "DUPLICATE",
    "REJECTED",
    "QUARANTINED",
}


def wire_batch(batch: DeviceBatch) -> dict[str, object]:
    value = batch.model_dump(mode="json")
    for row, event in zip(value["events"], batch.events, strict=True):
        row["measured_at"] = (
            event.measured_at.astimezone(ZONE).isoformat()
            if event.measured_at
            else None
        )
    return cast(dict[str, object], value)


class Queue(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1] = 1
    synthetic_test: Literal[True] = True
    batch: DeviceBatch
    acks: tuple[DeviceAck, ...] = ()
    projection_status: Literal["UNKNOWN", "SYNCED", "PENDING", "OBSOLETE"] = "UNKNOWN"

    @field_serializer("batch")
    def serialize_batch(self, value: DeviceBatch) -> dict[str, object]:
        return wire_batch(value)

    @model_validator(mode="after")
    def validate_acks(self) -> "Queue":
        events = {event.sequence for event in self.batch.events}
        sequences = [ack.sequence for ack in self.acks]
        if len(set(sequences)) != len(sequences) or not set(sequences) <= events:
            raise ValueError("ACKs must identify unique events in the original queue")
        return self

    def pending(self) -> DeviceBatch | None:
        acknowledged = {ack.sequence for ack in self.acks}
        remaining = tuple(
            event for event in self.batch.events if event.sequence not in acknowledged
        )
        return (
            self.batch.model_copy(update={"events": remaining}) if remaining else None
        )


def save(path: Path, queue: Queue) -> None:
    # Atomic replacement of this local synthetic queue; no token is stored.
    temporary = path.with_name(path.name + ".pending")
    descriptor = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(descriptor, "w") as output:
            output.write(queue.model_dump_json(indent=2) + "\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def endpoint_url(value: str) -> str:
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path
        or parsed.query
        or parsed.fragment
        or parsed.port is None
        or value != f"https://{parsed.hostname}:{parsed.port}"
        or not 1024 <= parsed.port <= 65535
    ):
        raise ValueError("Use an exact private direct HTTPS origin and dedicated port")
    pilot_address(parsed.hostname or "")
    return value + "/api/v1/device/telemetry"


def send(
    queue: Queue,
    endpoint: str,
    credential: SecretStr,
    transport: httpx.Client,
    *,
    replay: bool = False,
) -> Queue:
    url = endpoint_url(endpoint)
    identity = DeviceCredential.parse(credential.get_secret_value())
    pending = queue.batch if replay else queue.pending()
    if pending is None:
        return queue
    response = transport.post(
        url,
        json=wire_batch(pending),
        headers={"Authorization": "Bearer " + credential.get_secret_value()},
    )
    # A failed or lost response never marks events acknowledged, including partial commits.
    if response.status_code != 200:
        retry = response.headers.get("Retry-After")
        raise UploadFailure(
            response.status_code, int(retry) if retry and retry.isdigit() else None
        )
    ack = BatchAck.model_validate(response.json())
    if (
        (ack.binding_id, ack.energy_epoch) != (pending.binding_id, pending.energy_epoch)
        or [a.sequence for a in ack.acks] != [e.sequence for e in pending.events]
        or any(a.quality not in TERMINAL for a in ack.acks)
        or any(
            a.reading_id
            != hashlib.sha256(
                f"{identity.device_id}:{pending.energy_epoch}:{a.sequence}".encode()
            ).hexdigest()
            or (a.quality == "DUPLICATE" and a.original_quality is None)
            for a in ack.acks
        )
    ):
        raise ValueError("ACK does not exactly identify the submitted batch")
    return Queue(
        batch=queue.batch,
        acks=tuple(ack.acks) if replay else (*queue.acks, *ack.acks),
        projection_status=ack.projection_status,
    )


class UploadFailure(Exception):
    def __init__(self, status: int, retry_after: int | None):
        self.status, self.retry_after = status, retry_after
        super().__init__("Upload did not complete; original queue remains pending")


def capture(binding: str, epoch: str, count: int, seconds: int) -> Queue:
    if not 1 <= count <= 12 or not 1 <= seconds <= 10:
        raise ValueError("Finite capture: 1–12 events, 1–10 seconds between events")
    events = []
    for sequence in range(count):
        if sequence:
            time.sleep(seconds)
        at = datetime.now(UTC).astimezone(ZONE)
        status = (
            "WARMUP"
            if sequence == 0
            else "NO_DATA"
            if sequence == count - 1 and count > 2
            else "VALID"
        )
        energy = Decimal("0.123") + Decimal("12.4") * Decimal(
            sequence * seconds
        ) / Decimal(3600000)
        events.append(
            {
                "sequence": sequence,
                "measured_at": at.isoformat(),
                "clock_status": "RTC_OK",
                "uptime_ms": sequence * seconds * 1000,
                "sensor_status": status,
                "measurements": {
                    "voltage_v": "247.0",
                    "current_a": "0.077",
                    "power_w": "12.4",
                    "cumulative_kwh": format(
                        energy.quantize(Decimal("0.000000001")), "f"
                    ),
                    "frequency_hz": "50.0",
                    "power_factor": "0.65",
                }
                if status == "VALID"
                else None,
            }
        )
    return Queue(
        batch=DeviceBatch.model_validate(
            {
                "schema_version": 1,
                "binding_id": binding,
                "energy_epoch": epoch,
                "events": events,
            }
        )
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--ca", required=True, type=Path)
    parser.add_argument("--queue", required=True, type=Path)
    parser.add_argument("--binding-id")
    parser.add_argument("--energy-epoch")
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--seconds", type=int, default=5)
    parser.add_argument(
        "--replay",
        action="store_true",
        help="Replay original events, including acknowledged events",
    )
    args = parser.parse_args()
    try:
        config = Settings(_env_file=None)
        endpoint_url(args.endpoint)
    except ValueError:
        parser.error("Invalid Local emulator profile or direct HTTPS origin")
    if (
        config.is_staging
        or not config.use_emulators
        or config.project_id != "demo-eazy-local"
        or not config.device_telemetry_enabled
    ):
        parser.error("Explicit Local demo/emulator pilot opt-in required")
    path = args.queue.resolve()
    if not path.is_relative_to(Path(tempfile.gettempdir()).resolve()):
        parser.error("Keep private synthetic queue files in the OS temporary directory")
    if not sys.stdin.isatty():
        parser.error(
            "Read credential only from a private interactive terminal; no argv or log tokens"
        )
    credential = SecretStr(getpass.getpass("Synthetic pilot credential (hidden): "))
    try:
        if path.exists():
            queue = Queue.model_validate_json(path.read_bytes())
            if args.binding_id and args.binding_id != queue.batch.binding_id:
                raise ValueError("A queued batch cannot change its original binding")
            if args.energy_epoch and args.energy_epoch != queue.batch.energy_epoch:
                raise ValueError(
                    "A queued batch cannot change its original energy epoch"
                )
        else:
            if not args.binding_id or not args.energy_epoch:
                parser.error(
                    "New queue requires explicit fresh binding and energy epoch"
                )
            queue = capture(
                args.binding_id, args.energy_epoch, args.count, args.seconds
            )
            save(path, queue)
        # The generator cannot impersonate an unverified physical pilot binding.
        from eazy.management.firestore import FirestoreManagementRepository
        from eazy.telemetry.device_credentials import authorize
        from eazy.telemetry.sources import binding_origin

        repository = FirestoreManagementRepository(config)
        try:
            binding = repository.run(
                lambda tx: authorize(
                    tx,
                    DeviceCredential.parse(credential.get_secret_value()),
                    queue.batch.binding_id,
                    queue.batch.energy_epoch,
                )
            )
            if binding_origin(binding) != "SYNTHETIC_TEST":
                raise ValueError(
                    "Synthetic uploads require an operator-issued synthetic binding"
                )
        finally:
            repository.close()
        trust = ssl.create_default_context(cafile=str(args.ca))
        trust.minimum_version = ssl.TLSVersion.TLSv1_2
        with httpx.Client(verify=trust, timeout=15, follow_redirects=False) as client:
            result = send(queue, args.endpoint, credential, client, replay=args.replay)
        save(path, result)
        print(
            json.dumps(
                {
                    "synthetic_test": True,
                    "acknowledged": len(result.acks),
                    "faults": [
                        a.sequence
                        for a in result.acks
                        if a.quality in {"REJECTED", "QUARANTINED"}
                    ],
                    "projection_status": result.projection_status,
                }
            )
        )
        return 0
    except UploadFailure as failure:
        print(
            json.dumps(
                {
                    "http_status": failure.status,
                    "retry_after": failure.retry_after,
                    "queue_advanced": False,
                }
            )
        )
    except (ValueError, OSError, AppError, httpx.HTTPError):
        print(
            json.dumps(
                {"outcome": "VALIDATION_OR_TRANSPORT_FAILURE", "queue_advanced": False}
            )
        )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
