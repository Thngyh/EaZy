"""Bounded JSON upload on the dedicated direct-TLS pilot listener."""

import asyncio
import json

from fastapi import APIRouter, Request
from starlette.concurrency import run_in_threadpool

from eazy.domain import AppError
from eazy.management.ports import Record
from eazy.telemetry.api import service
from eazy.telemetry.device_credentials import DeviceCredential, authenticate, denied
from eazy.telemetry.device_models import MAX_BODY_BYTES, BatchAck, DeviceBatch
from eazy.telemetry.device_service import DeviceTelemetryService
from eazy.telemetry.device_transport import pilot_address

router = APIRouter()


def require_transport(request: Request) -> None:
    if request.url.scheme != "https":
        raise AppError("DEVICE_TLS_REQUIRED", "Direct HTTPS is required.", 403)
    try:
        peer = pilot_address(request.client.host) if request.client else None
    except ValueError:
        peer = None
    if peer not in request.app.state.device_peers or any(
        name in request.headers for name in ("forwarded", "x-forwarded-for", "x-forwarded-proto")
    ):
        raise AppError(
            "DEVICE_PEER_DENIED", "Direct connection from an allowed test peer required.", 403
        )


def unique_fields(pairs: list[tuple[str, object]]) -> Record:
    result: Record = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


async def read_batch(request: Request) -> DeviceBatch:
    if (
        request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        != "application/json"
        or request.headers.get("content-encoding", "identity").lower() != "identity"
    ):
        raise AppError("DEVICE_JSON_REQUIRED", "Send uncompressed application/json.", 415)
    body = bytearray()
    try:
        async with asyncio.timeout(10):
            async for chunk in request.stream():
                if len(body) + len(chunk) > MAX_BODY_BYTES:
                    raise AppError("DEVICE_BODY_TOO_LARGE", "Request exceeds 64 KiB.", 413)
                body.extend(chunk)
    except TimeoutError:
        raise AppError("DEVICE_UPLOAD_TIMEOUT", "Request upload timed out.", 408, True) from None
    try:
        return DeviceBatch.model_validate(
            json.loads(body.decode("utf-8"), object_pairs_hook=unique_fields)
        )
    except (ValueError, RecursionError):
        raise AppError("INVALID_DEVICE_BATCH", "Device batch validation failed.", 422) from None


@router.post("/device/telemetry", response_model=BatchAck)
async def upload(request: Request) -> BatchAck:
    require_transport(request)
    headers = request.headers.getlist("authorization")
    if len(headers) != 1:
        raise denied()
    scheme, _, token = headers[0].partition(" ")
    if scheme.lower() != "bearer":
        raise denied()
    credential = DeviceCredential.parse(token)
    telemetry = service(request)
    await run_in_threadpool(telemetry.repository.run, lambda tx: authenticate(tx, credential))
    batch = await read_batch(request)
    return await run_in_threadpool(DeviceTelemetryService(telemetry).ingest, credential, batch)
