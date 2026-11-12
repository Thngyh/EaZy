"""Default-off, loopback-only device ingress (LAN devices require a trusted TLS proxy)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import ValidationError

from eazy.api import current_principal
from eazy.domain import AppError, Principal
from eazy.management.models import EntityId
from eazy.management.ports import Record
from eazy.telemetry.device_models import DeviceBatch
from eazy.telemetry.device_service import DeviceService

router = APIRouter()
device_bearer = HTTPBearer(auto_error=False)


def service(request: Request) -> DeviceService:
    return DeviceService(
        request.app.state.management_repository,
        request.app.state.telemetry_projection,
        request.app.state.settings,
    )


def local_only(request: Request) -> None:
    # Bind the API to loopback. TLS-verified LAN devices reach it through a local
    # reverse proxy, never through an exposed plain-HTTP API or emulator port.
    if not request.client or request.client.host not in {"127.0.0.1", "::1", "localhost"}:
        raise AppError("LOCAL_ONLY", "Device management is local only.", 403)


Service = Annotated[DeviceService, Depends(service)]
Owner = Annotated[Principal, Depends(current_principal)]
DeviceToken = Annotated[HTTPAuthorizationCredentials | None, Depends(device_bearer)]


@router.post("/devices/{device_id}/telemetry-credential")
def issue(device_id: EntityId, request: Request, owner: Owner, s: Service) -> Record:
    s.enabled()
    local_only(request)
    return s.issue(owner, device_id)


@router.delete("/devices/{device_id}/telemetry-credential")
def revoke(device_id: EntityId, request: Request, owner: Owner, s: Service) -> Record:
    s.enabled()
    local_only(request)
    return s.revoke(owner, device_id)


@router.post("/device/telemetry")
async def ingest(request: Request, credentials: DeviceToken, s: Service) -> Record:
    # Feature/transport guards execute BEFORE JSON parsing. Disabled routes return 404
    # even on invalid payloads and old Stage 3 denied POST regression tests.
    s.enabled()
    local_only(request)
    if credentials is None:
        raise AppError("INVALID_DEVICE_CREDENTIAL", "Device authentication failed.", 401)
    raw = await request.body()
    if len(raw) > 65536:
        raise AppError("REQUEST_TOO_LARGE", "Device batch exceeds the limit.", 413)
    try:
        payload = DeviceBatch.model_validate_json(raw)
    except ValidationError:
        raise AppError("INVALID_REQUEST", "Device telemetry payload is invalid.", 422) from None
    return s.ingest(credentials.credentials, payload)
