"""Loopback-only composition for synthetic local account journeys; never uses ADC."""

import os
import secrets
from collections.abc import AsyncIterator
from contextlib import ExitStack, asynccontextmanager
from urllib.parse import urlsplit

import requests
from fastapi import FastAPI

from eazy.accounts.firebase_reader import FirebaseAccountReader
from eazy.accounts.firebase_writer import FirebaseClaimsAdmin
from eazy.accounts.models import AccountResponse, OnboardingRequest, configured_registration_epoch
from eazy.accounts.service import AccountService
from eazy.accounts.worker import create_worker_app
from eazy.accounts.writer import OnboardingService
from eazy.config import Settings
from eazy.domain import AppError
from eazy.firebase_identity import FirebaseIdentityAdapter
from eazy.main import create_app
from eazy.management.firestore import FirestoreManagementRepository


def local_configuration() -> tuple[Settings, str, str]:
    config = Settings(_env_file=None)
    if config.is_staging or config.project_id != "demo-eazy-local" or not config.use_emulators:
        raise ValueError("Only the synthetic demo project and loopback emulators are permitted")
    _ = config.local_hosts  # Validate every emulator destination before constructing SDKs.
    secret, url = loopback_configuration()
    return config, secret, url


def loopback_configuration() -> tuple[str, str]:
    secret = os.environ.get("EAZY_ONBOARDING_LOCAL_CALLER_TOKEN", "")
    if len(secret) < 32 or any(c.isspace() or ord(c) < 32 for c in secret):
        raise ValueError("Generate a local ephemeral caller token; never print or commit it")
    url = os.environ.get("EAZY_ONBOARDING_LOCAL_WORKER_URL", "http://127.0.0.1:8002")
    parsed = urlsplit(url)
    if (
        parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or parsed.port is None
        or parsed.username
        or parsed.password
        or parsed.path
        or parsed.query
        or parsed.fragment
        or url != f"http://127.0.0.1:{parsed.port}"
    ):
        raise ValueError("Only an explicit loopback worker is permitted")
    return secret, url


class LocalCaller:
    def __init__(self, secret: str) -> None:
        self.secret = secret

    def verify(self, token: str) -> None:
        if not secrets.compare_digest(self.secret, token):
            raise AppError("CALLER_DENIED", "Local caller denied.", 403)


class LoopbackProxy:
    available = True

    def __init__(self, secret: str, url: str) -> None:
        self.secret, self.url = secret, url

    def submit(self, token: str, body: OnboardingRequest) -> AccountResponse:
        secret, url = self.secret, self.url
        try:
            response = requests.post(
                url + "/internal/onboarding",
                json=body.model_dump(),
                headers={
                    "Authorization": "Bearer " + secret,
                    "X-EaZy-Caller-Token": secret,
                    "X-EaZy-User-Token": token,
                },
                timeout=(2, 8),
                allow_redirects=False,
            )
            if response.status_code == 200:
                return AccountResponse.model_validate(response.json())
            error = response.json().get("error", {})
            if response.status_code in {401, 403, 409, 422, 503}:
                raise AppError(
                    str(error.get("code", "ONBOARDING_UNAVAILABLE")),
                    "Local onboarding did not complete.",
                    response.status_code,
                    response.status_code == 503,
                )
        except AppError:
            raise
        except Exception:
            pass
        raise AppError("ONBOARDING_UNAVAILABLE", "Local worker is unavailable.", 503, True)


class LocalProxy:
    available = True

    def submit(self, token: str, body: OnboardingRequest) -> AccountResponse:
        _, secret, url = local_configuration()
        return LoopbackProxy(secret, url).submit(token, body)


def create_local_worker() -> FastAPI:
    config, secret, _ = local_configuration()
    resources = ExitStack()
    try:
        identity = FirebaseIdentityAdapter(config)
        resources.callback(identity.close)
        repository = FirestoreManagementRepository(config)
        resources.callback(repository.close)
        epoch = int(os.environ["EAZY_ONBOARDING_REGISTRATION_EPOCH"])
        service = OnboardingService(
            identity, FirebaseClaimsAdmin(identity), repository, registration_epoch=epoch
        )

        @asynccontextmanager
        async def lifespan(app: FastAPI) -> AsyncIterator[None]:
            with resources:
                yield

        return create_worker_app(
            service, LocalCaller(secret), project_id=config.project_id, lifespan=lifespan
        )
    except Exception:
        resources.close()
        raise


def create_local_api() -> FastAPI:
    config, _, _ = local_configuration()
    # Own only these account adapters; the main app owns its existing business adapters.
    resources = ExitStack()
    try:
        identity = FirebaseIdentityAdapter(config)
        resources.callback(identity.close)
        repository = FirestoreManagementRepository(config)
        resources.callback(repository.close)
        service = AccountService(
            identity,
            FirebaseAccountReader(identity),
            repository,
            LocalProxy(),
            registration_epoch=configured_registration_epoch(),
        )
        app = create_app(config, account_service=service)
        original = app.router.lifespan_context

        @asynccontextmanager
        async def lifespan(current: FastAPI) -> AsyncIterator[None]:
            with resources:
                async with original(current):
                    yield

        app.router.lifespan_context = lifespan
        return app
    except Exception:
        resources.close()
        raise
