"""Independent private HTTP boundary: Google caller identity AND Firebase user identity."""

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import Annotated, Protocol
from uuid import uuid4

import requests
from fastapi import Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.security import HTTPAuthorizationCredentials
from google.oauth2 import id_token

from eazy.accounts.models import STAGING_PROJECT, AccountResponse, OnboardingRequest
from eazy.accounts.writer import OnboardingService
from eazy.api import ErrorDetail, ErrorResponse, bearer
from eazy.cloud import BoundedRequest
from eazy.domain import AppError
from eazy.staging_security import StagingRequestLimits


class CallerVerifier(Protocol):
    def verify(self, token: str) -> None: ...


class GoogleCallerVerifier:
    def __init__(self, audience: str, caller_email: str) -> None:
        self.audience, self.caller_email = audience, caller_email

    def verify(self, token: str) -> None:
        try:
            with requests.Session() as session:
                claims = id_token.verify_oauth2_token(  # type: ignore[no-untyped-call]  # Vendor verifier.
                    token, BoundedRequest(session=session), self.audience
                )
            if claims.get("email") != self.caller_email or claims.get("email_verified") is not True:
                raise ValueError("Wrong caller")
        except Exception:
            raise AppError("CALLER_DENIED", "Worker caller is not permitted.", 403) from None


def create_worker_app(
    service: OnboardingService,
    caller: CallerVerifier,
    *,
    project_id: str = STAGING_PROJECT,
    lifespan: Callable[[FastAPI], AbstractAsyncContextManager[None]] | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def no_resources(app: FastAPI) -> AsyncIterator[None]:
        yield

    # Resource ownership is normally handled by worker_runtime's wrapping lifespan.
    app = FastAPI(
        docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan or no_resources
    )
    app.add_middleware(StagingRequestLimits, allowed_origins=[])

    def error(request: Request, value: AppError) -> JSONResponse:
        return JSONResponse(
            ErrorResponse(
                error=ErrorDetail(
                    code=value.code,
                    message=value.message,
                    request_id=request.state.request_id,
                    retryable=value.retryable,
                )
            ).model_dump(),
            status_code=value.status,
        )

    @app.middleware("http")
    async def context(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request.state.request_id = uuid4().hex
        try:
            response = await call_next(request)
        except Exception:
            response = error(request, AppError("INTERNAL_ERROR", "Request unavailable.", 500))
        response.headers.update(
            {
                "X-Request-ID": request.state.request_id,
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
            }
        )
        return response

    @app.exception_handler(AppError)
    async def domain_error(request: Request, value: AppError) -> JSONResponse:
        return error(request, value)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, value: RequestValidationError) -> JSONResponse:
        return error(request, AppError("INVALID_REQUEST", "Invalid account fields.", 422))

    def trusted_caller(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
        caller_token: Annotated[str | None, Header(alias="X-EaZy-Caller-Token")] = None,
    ) -> None:
        if credentials is None or caller_token is None:
            raise AppError("CALLER_DENIED", "Worker caller is required.", 403)
        # Preserve a full signed token for application verification independently
        # of any platform treatment of the standard Authorization header.
        caller.verify(caller_token)

    @app.get("/internal/health", dependencies=[Depends(trusted_caller)])
    def health() -> dict[str, str]:
        return {"status": "ok", "project_id": project_id}

    @app.post("/internal/onboarding", dependencies=[Depends(trusted_caller)])
    def onboard(
        body: OnboardingRequest,
        user_token: Annotated[str | None, Header(alias="X-EaZy-User-Token")] = None,
    ) -> AccountResponse:
        if user_token is None:
            raise AppError("AUTH_REQUIRED", "Firebase user identity is required.", 401)
        return service.onboard(user_token, body)

    return app
