"""A roleless identity can access only its own account/onboarding, not business routes."""

from typing import Annotated, cast

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials

from eazy.accounts.models import AccountResponse, OnboardingRequest, ProfileUpdate
from eazy.accounts.service import AccountService
from eazy.api import bearer
from eazy.domain import AppError

router = APIRouter(prefix="/account", tags=["account"])


def account_service(request: Request) -> AccountService:
    service = getattr(request.app.state, "accounts", None)
    if service is None:
        raise AppError("ACCOUNT_UNAVAILABLE", "Account service is unavailable.", 503, True)
    return cast(AccountService, service)


def account_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> str:
    if credentials is None:
        raise AppError("AUTH_REQUIRED", "A Firebase Bearer token is required.", 401)
    return credentials.credentials


@router.get("", response_model=AccountResponse)
def status(
    token: Annotated[str, Depends(account_token)],
    service: Annotated[AccountService, Depends(account_service)],
) -> AccountResponse:
    return service.status(token)


@router.patch("/profile", response_model=AccountResponse)
def profile(
    body: ProfileUpdate,
    token: Annotated[str, Depends(account_token)],
    service: Annotated[AccountService, Depends(account_service)],
) -> AccountResponse:
    return service.update_profile(token, body)


@router.post("/onboarding", response_model=AccountResponse)
def onboard(
    body: OnboardingRequest,
    token: Annotated[str, Depends(account_token)],
    service: Annotated[AccountService, Depends(account_service)],
) -> AccountResponse:
    return service.onboard(token, body)


@router.post("/registration-draft", response_model=AccountResponse)
def registration_draft(
    body: OnboardingRequest,
    token: Annotated[str, Depends(account_token)],
    service: Annotated[AccountService, Depends(account_service)],
) -> AccountResponse:
    return service.save_registration_draft(token, body)
