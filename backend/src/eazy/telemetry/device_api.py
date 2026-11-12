"""Default-off device ingress; distinct from Firebase user authentication."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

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


Service = Annotated[DeviceService, Depends(service)]
Owner = Annotated[Principal, Depends(current_principal)]
DeviceToken = Annotated[HTTPAuthorizationCredentials | None, Depends(device_bearer)]


@router.post("/devices/{device_id}/telemetry-credential")
def issue(device_id: EntityId, owner: Owner, s: Service) -> Record:
    return s.issue(owner, device_id)


@router.delete("/devices/{device_id}/telemetry-credential")
def revoke(device_id: EntityId, owner: Owner, s: Service) -> Record:
    return s.revoke(owner, device_id)


@router.post("/device/telemetry")
def ingest(
    payload: DeviceBatch, credentials: DeviceToken, s: Service,
    content_length: Annotated[str | None, Header()] = None,
) -> Record:
    s.enabled()
    if content_length:
        try:
            too_large = int(content_length) > 65536
        except ValueError:
            too_large = True
        if too_large:
            raise AppError("REQUEST_TOO_LARGE", "Device batch exceeds the limit.", 413)
    if credentials is None:
        raise AppError("INVALID_DEVICE_CREDENTIAL", "Device authentication failed.", 401)
    return s.ingest(credentials.credentials, payload)
