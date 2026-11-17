"""Transport models and identity dependency; no business calculations."""

from typing import Annotated, Literal

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict

from eazy.domain import AppError, Principal, Role


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    environment: Literal["development", "test", "staging"]
    firebase_mode: Literal["emulators", "cloud"] = "emulators"
    project_id: str


class IdentityProbeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    platform: Literal["OWNER_WEB", "TENANT_ANDROID", "OWNER_ANDROID"]


class IdentityResponse(BaseModel):
    uid: str
    role: Role


class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str
    retryable: bool = False
    details: dict[str, str] = {}


class ErrorResponse(BaseModel):
    error: ErrorDetail


bearer = HTTPBearer(auto_error=False)


def current_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Principal:
    if credentials is None:
        raise AppError("AUTH_REQUIRED", "A Firebase Bearer token is required.", 401)
    principal: Principal = request.app.state.authentication.authenticate(credentials.credentials)
    return principal
