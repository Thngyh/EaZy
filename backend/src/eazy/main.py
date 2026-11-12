"""Application composition root. Importing this module does not contact Firebase."""

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from ipaddress import IPv4Address
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException

from eazy.api import (
    ErrorDetail,
    ErrorResponse,
    HealthResponse,
    IdentityProbeRequest,
    IdentityResponse,
    current_principal,
)
from eazy.config import Settings, load_settings
from eazy.domain import AppError, IdentityRepository, Principal, ScopeRepository, TokenVerifier
from eazy.firebase_identity import FirebaseIdentityAdapter
from eazy.logging import configure_logging
from eazy.management.api import router as management_router
from eazy.management.firestore import FirestoreManagementRepository, FirestoreScopeRepository
from eazy.management.ports import ManagementRepository
from eazy.pricing.api import router as pricing_router
from eazy.repositories import DenyAllScopeRepository
from eazy.services import AuthenticationService, AuthorizationService
from eazy.telemetry.api import router as telemetry_router
from eazy.telemetry.device_api import router as device_router
from eazy.telemetry.device_transport import pilot_address
from eazy.telemetry.ports import LatestProjection
from eazy.telemetry.rtdb import RtdbProjection
from eazy.wallets.api import router as wallet_router


def create_app(
    settings: Settings | None = None,
    *,
    verifier: TokenVerifier | None = None,
    identities: IdentityRepository | None = None,
    scopes: ScopeRepository | None = None,
    management_repository: ManagementRepository | None = None,
    telemetry_projection: LatestProjection | None = None,
    device_peers: frozenset[IPv4Address] | None = None,
) -> FastAPI:
    config = settings or load_settings()
    device_listener = device_peers is not None
    if device_listener and (
        not config.device_telemetry_enabled
        or not device_peers
        or any(pilot_address(str(peer)) != peer for peer in device_peers)
    ):
        raise ValueError("Pilot ingress requires opt-in and an explicit private peer allowlist")
    logger = configure_logging()
    if (verifier is None) != (identities is None):
        raise ValueError("Verifier and identity repository must be supplied together")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = config
        adapter = None
        if device_listener:
            app.state.device_peers = device_peers
        elif verifier is None or identities is None:
            adapter = FirebaseIdentityAdapter(config)
            app.state.authentication = AuthenticationService(adapter, adapter)
        else:
            app.state.authentication = AuthenticationService(verifier, identities)
        database = None
        if management_repository is None:
            database = FirestoreManagementRepository(config)
        app.state.management_repository = management_repository or database
        app.state.telemetry_projection = telemetry_projection or RtdbProjection(config)
        default_scopes: ScopeRepository = (
            FirestoreScopeRepository(database) if database else DenyAllScopeRepository()
        )
        app.state.authorization = AuthorizationService(scopes or default_scopes)
        try:
            yield
        finally:
            if adapter is not None:
                adapter.close()
            if database is not None:
                database.close()

    app = FastAPI(
        title="EaZy Local API",
        version="0.4.0",
        lifespan=lifespan,
        openapi_url=None if device_listener else "/openapi.json",
        responses={
            status: {"model": ErrorResponse} for status in (401, 403, 404, 409, 422, 429, 500, 503)
        },
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[] if device_listener else config.origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-Request-ID"],
    )

    def failure(request: Request, error: AppError) -> JSONResponse:
        body = ErrorResponse(
            error=ErrorDetail(
                code=error.code,
                message=error.message,
                request_id=request.state.request_id,
                retryable=error.retryable,
            )
        )
        headers = {"WWW-Authenticate": "Bearer"} if error.status == 401 else {}
        if error.code == "DEVICE_RATE_LIMITED":
            headers["Retry-After"] = "60"
        headers["X-Request-ID"] = request.state.request_id
        return JSONResponse(status_code=error.status, content=body.model_dump(), headers=headers)

    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.request_id = uuid4().hex
        try:
            response = await call_next(request)
        except Exception:
            logger.error("internal_error", extra={"request_id": request.state.request_id})
            response = failure(
                request, AppError("INTERNAL_ERROR", "Request could not be completed.", 500)
            )
        response.headers["X-Request-ID"] = request.state.request_id
        if device_listener:
            response.headers["Cache-Control"] = "no-store"
        route = request.scope.get("route")
        logger.info(
            "request_completed",
            extra={
                "request_id": request.state.request_id,
                "method": request.method,
                "route": getattr(route, "path", "<unmatched>"),
                "status": response.status_code,
            },
        )
        return response

    @app.exception_handler(AppError)
    async def domain_error(request: Request, error: AppError) -> JSONResponse:
        return failure(request, error)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
        return failure(request, AppError("INVALID_REQUEST", "Request validation failed.", 422))

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException) -> JSONResponse:
        code = "NOT_FOUND" if error.status_code == 404 else "HTTP_ERROR"
        return failure(
            request, AppError(code, "HTTP request could not be completed.", error.status_code)
        )

    if device_listener:
        app.include_router(device_router, prefix=config.api_prefix)
        return app

    @app.get(config.api_prefix + "/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        # Liveness only; this does not assert emulator connectivity/readiness.
        return HealthResponse(environment=config.environment, project_id=config.project_id)

    @app.get(config.api_prefix + "/me", response_model=IdentityResponse)
    def me(principal: Annotated[Principal, Depends(current_principal)]) -> IdentityResponse:
        return IdentityResponse(uid=principal.uid, role=principal.role)

    @app.post(config.api_prefix + "/auth/verify", response_model=IdentityResponse)
    def verify_identity(
        body: IdentityProbeRequest,
        principal: Annotated[Principal, Depends(current_principal)],
    ) -> IdentityResponse:
        # Platform is diagnostic context only, never role selection or authorization.
        return IdentityResponse(uid=principal.uid, role=principal.role)

    app.include_router(management_router, prefix=config.api_prefix)
    app.include_router(telemetry_router, prefix=config.api_prefix)
    app.include_router(wallet_router, prefix=config.api_prefix)
    app.include_router(pricing_router, prefix=config.api_prefix)
    return app
