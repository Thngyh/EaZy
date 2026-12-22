"""Future private worker entrypoint. No cloud construction at import time."""

import os
import re
import sys
from collections.abc import AsyncIterator
from contextlib import ExitStack, asynccontextmanager

import uvicorn
from fastapi import FastAPI

from eazy.accounts.firebase_writer import FirebaseClaimsAdmin
from eazy.accounts.models import STAGING_PROJECT
from eazy.accounts.proxy import worker_url
from eazy.accounts.worker import GoogleCallerVerifier, create_worker_app
from eazy.accounts.writer import OnboardingService
from eazy.cloud import CloudFirestoreRepository, CloudIdentityAdapter, CloudRuntime
from eazy.config import Settings
from eazy.staging_runtime import server_port


def worker_configuration() -> tuple[Settings, str, str, int]:
    if (
        os.environ.get("EAZY_ENV") != "staging"
        or os.environ.get("FIREBASE_PROJECT_ID") != STAGING_PROJECT
        or os.environ.get("EAZY_ONBOARDING_ENABLED") != "true"
        or os.environ.get("EAZY_ONBOARDING_MIGRATION_REVIEWED") != "true"
        or not os.environ.get("EAZY_ONBOARDING_LEGAL_APPROVAL_REFERENCE", "").strip()
    ):
        raise ValueError("Explicit reviewed Staging onboarding configuration is required")
    settings = Settings(_env_file=None)
    audience = worker_url(os.environ.get("EAZY_ONBOARDING_WORKER_URL", ""))
    caller = os.environ.get("EAZY_ONBOARDING_CALLER_SERVICE_ACCOUNT", "")
    if (
        not re.fullmatch(
            r"[a-z][a-z0-9-]*@" + STAGING_PROJECT + r"\.iam\.gserviceaccount\.com", caller
        )
        or caller == settings.runtime_service_account
    ):
        raise ValueError("API caller and privileged worker must be distinct service accounts")
    epoch = os.environ.get("EAZY_ONBOARDING_REGISTRATION_EPOCH", "")
    if not re.fullmatch(r"[0-9]{1,10}", epoch) or int(epoch) <= 0:
        raise ValueError("A reviewed cutover epoch is required")
    return settings, audience, caller, int(epoch)


def create_onboarding_staging_app() -> FastAPI:
    settings, audience, caller, epoch = worker_configuration()
    resources = ExitStack()
    try:
        runtime = CloudRuntime(settings)
        resources.callback(runtime.close)
        identity = CloudIdentityAdapter(settings, runtime)
        resources.callback(identity.close)
        repository = CloudFirestoreRepository(settings, runtime)
        resources.callback(repository.close)
        service = OnboardingService(
            identity,
            FirebaseClaimsAdmin(identity),
            repository,
            registration_epoch=epoch,
        )

        @asynccontextmanager
        async def lifespan(app: FastAPI) -> AsyncIterator[None]:
            with resources:
                yield

        return create_worker_app(service, GoogleCallerVerifier(audience, caller), lifespan=lifespan)
    except Exception:
        resources.close()
        raise RuntimeError("Onboarding worker startup failed.") from None


def main() -> None:
    try:
        worker_configuration()
        port = server_port(os.environ.get("PORT"))
    except (RuntimeError, ValueError):
        print("Onboarding worker configuration is invalid.", file=sys.stderr)
        raise SystemExit(2) from None
    uvicorn.run(
        create_onboarding_staging_app,
        factory=True,
        host="0.0.0.0",
        port=port,
        access_log=False,
        log_config=None,
        proxy_headers=False,
    )


if __name__ == "__main__":
    main()
