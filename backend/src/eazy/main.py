"""Application composition root. Importing this module does not contact Firebase."""

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import ExitStack, asynccontextmanager
from ipaddress import IPv4Address
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException

from eazy.accounts.api import router as account_router
from eazy.accounts.firebase_reader import (
    FirebaseAccountReader,
    FirebaseAccountTokenVerifier,
    VerifiedAccountRoles,
)
from eazy.accounts.models import configured_registration_epoch
from eazy.accounts.proxy import PrivateOnboardingProxy
from eazy.accounts.service import AccountService
from eazy.alerts.api import router as alert_router
from eazy.analysis.api import router as analysis_router
from eazy.api import (
    ErrorDetail,
    ErrorResponse,
    HealthResponse,
    IdentityProbeRequest,
    IdentityResponse,
    current_principal,
)
from eazy.cloud import (
    CloudFirestoreRepository,
    CloudIdentityAdapter,
    CloudRtdbProjection,
    CloudRuntime,
)
from eazy.config import Settings, load_settings
from eazy.demonstrations.api import capabilities_router as demonstration_capabilities_router
from eazy.demonstrations.api import router as control_demo_router
from eazy.demonstrations.service import ControlDemonstrations
from eazy.domain import AppError, IdentityRepository, Principal, ScopeRepository, TokenVerifier
from eazy.firebase_identity import FirebaseIdentity, FirebaseIdentityAdapter
from eazy.logging import configure_logging
from eazy.management.api import router as management_router
from eazy.management.firestore import FirestoreManagementRepository, FirestoreScopeRepository
from eazy.management.ports import ManagementRepository
from eazy.notifications.api import router as notification_router
from eazy.pricing.api import router as pricing_router
from eazy.repositories import DenyAllScopeRepository
from eazy.services import AuthenticationService, AuthorizationService
from eazy.staging_security import StagingRequestLimits, StagingRequestLog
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
    account_service: AccountService | None = None,
    device_peers: frozenset[IPv4Address] | None = None,
) -> FastAPI:
    config = settings or load_settings()
    device_listener = device_peers is not None
    if config.control_demo_enabled or config.analysis_enabled:
        config.validate_profile()
    if device_listener:
        # Recheck even model_copy/model_construct callers before creating adapters.
        config.validate_profile()
        if (
            config.environment not in {"development", "test"}
            or not config.device_telemetry_enabled
            or not device_peers
            or any(pilot_address(str(peer)) != peer for peer in device_peers)
        ):
            raise ValueError("Pilot ingress requires Local opt-in and explicit private peers")
    if config.is_staging:
        config.assert_staging_environment()
    logger = configure_logging()
    request_log = StagingRequestLog() if config.is_staging else None
    if (verifier is None) != (identities is None):
        raise ValueError("Verifier and identity repository must be supplied together")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if config.is_staging:
            config.assert_staging_environment()
        with ExitStack() as stack:
            app.state.settings = config
            runtime = None
            if config.is_staging and (
                verifier is None or management_repository is None or telemetry_projection is None
            ):
                runtime = CloudRuntime(config)
                stack.callback(runtime.close)
            adapter: FirebaseIdentity | None = None
            if device_listener:
                app.state.device_peers = device_peers
            elif verifier is None or identities is None:
                adapter = (
                    CloudIdentityAdapter(config, runtime)
                    if runtime
                    else FirebaseIdentityAdapter(config)
                )
                stack.callback(adapter.close)
                app.state.authentication = AuthenticationService(
                    FirebaseAccountTokenVerifier(adapter),
                    VerifiedAccountRoles(FirebaseAccountReader(adapter)),
                )
            else:
                app.state.authentication = AuthenticationService(verifier, identities)
            database = None
            if management_repository is None:
                database = (
                    CloudFirestoreRepository(config, runtime)
                    if runtime
                    else FirestoreManagementRepository(config)
                )
                stack.callback(database.close)
            app.state.management_repository = management_repository or database
            if config.control_demo_enabled and not device_listener:
                app.state.control_demonstrations = ControlDemonstrations(
                    app.state.management_repository
                )
            app.state.telemetry_projection = telemetry_projection or (
                CloudRtdbProjection(config, runtime) if runtime else RtdbProjection(config)
            )
            default_scopes: ScopeRepository = (
                FirestoreScopeRepository(database) if database else DenyAllScopeRepository()
            )
            app.state.authorization = AuthorizationService(scopes or default_scopes)
            app.state.accounts = account_service
            if account_service is None and adapter is not None and database is not None:
                gateway = PrivateOnboardingProxy.configured(runtime) if runtime else None
                app.state.accounts = AccountService(
                    adapter,
                    FirebaseAccountReader(adapter),
                    database,
                    gateway,
                    registration_epoch=configured_registration_epoch(),
                )
            try:
                yield
            finally:
                if request_log is not None:
                    request_log.flush(logger)

    app = FastAPI(
        title="EaZy Staging API" if config.is_staging else "EaZy Local API",
        version="0.4.0",
        lifespan=lifespan,
        docs_url=None if config.is_staging or device_listener else "/docs",
        redoc_url=None if config.is_staging or device_listener else "/redoc",
        openapi_url=None if config.is_staging or device_listener else "/openapi.json",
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

    if config.is_staging:
        app.add_middleware(StagingRequestLimits, allowed_origins=config.origins)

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
            if not config.is_staging:
                logger.error("internal_error", extra={"request_id": request.state.request_id})
            response = failure(
                request, AppError("INTERNAL_ERROR", "Request could not be completed.", 500)
            )
        response.headers["X-Request-ID"] = request.state.request_id
        if device_listener:
            response.headers["Cache-Control"] = "no-store"
        if config.is_staging:
            response.headers["Cache-Control"] = (
                "no-store"
                if request.method == "GET" and request.url.path == config.api_prefix + "/health"
                else "private, no-store"
            )
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Referrer-Policy"] = "no-referrer"
        route = request.scope.get("route")
        if request_log is not None:
            request_log.record(
                logger,
                request.state.request_id,
                request.method,
                getattr(route, "path", "<unmatched>"),
                response.status_code,
            )
        else:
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
        return HealthResponse(
            environment=config.environment,
            project_id=config.project_id,
            firebase_mode="cloud" if config.is_staging else "emulators",
        )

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

    app.include_router(account_router, prefix=config.api_prefix)
    app.include_router(management_router, prefix=config.api_prefix)
    app.include_router(telemetry_router, prefix=config.api_prefix)
    app.include_router(wallet_router, prefix=config.api_prefix)
    app.include_router(pricing_router, prefix=config.api_prefix)
    app.include_router(alert_router, prefix=config.api_prefix)
    if (
        config.environment in {"development", "test"}
        and config.use_emulators
        and config.project_id == "demo-eazy-local"
    ):
        app.include_router(demonstration_capabilities_router, prefix=config.api_prefix)
        app.include_router(control_demo_router, prefix=config.api_prefix)
        app.include_router(analysis_router, prefix=config.api_prefix)
        app.include_router(notification_router, prefix=config.api_prefix)
    return app
