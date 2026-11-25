"""Private worker invocation; ordinary API keeps Firebase Auth read-only permissions."""

import os
import re
from urllib.parse import urlsplit

import requests
from google.auth.compute_engine import IDTokenCredentials

from eazy.accounts.models import STAGING_PROJECT, AccountResponse, OnboardingRequest
from eazy.cloud import CloudRuntime
from eazy.domain import AppError


def worker_url(value: str) -> str:
    parsed = urlsplit(value)
    if (
        any(ord(c) <= 32 or ord(c) == 127 or c.isspace() for c in value)
        or "\\" in value
        or parsed.scheme != "https"
        or not parsed.hostname
        or not re.fullmatch(
            r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*\.run\.app",
            parsed.hostname,
        )
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path
        or parsed.port not in {None, 443}
        or value != "https://" + parsed.hostname
    ):
        raise ValueError("A reviewed canonical private Cloud Run worker URL is required")
    return value


class PrivateOnboardingProxy:
    available = True

    def __init__(self, runtime: CloudRuntime, url: str) -> None:
        if runtime.settings.project_id != STAGING_PROJECT:
            raise ValueError("Account onboarding is restricted to the approved Staging project")
        self.runtime, self.url = runtime, worker_url(url)

    @classmethod
    def configured(cls, runtime: CloudRuntime) -> "PrivateOnboardingProxy | None":
        url = os.environ.get("EAZY_ONBOARDING_WORKER_URL")
        if url is None:
            return None
        if os.environ.get("EAZY_ONBOARDING_ENABLED") != "true":
            raise ValueError("Worker configuration requires explicit onboarding enablement")
        return cls(runtime, url)

    def submit(self, token: str, body: OnboardingRequest) -> AccountResponse:
        self.runtime.assert_configuration()
        try:
            # Metadata-issued identity token; no service-account key or Firebase user update.
            credential = IDTokenCredentials(  # type: ignore[no-untyped-call]  # Vendor constructor.
                self.runtime.request,
                target_audience=self.url,
                use_metadata_identity_endpoint=True,
            )
            credential.refresh(self.runtime.request)  # type: ignore[no-untyped-call]
            if credential.service_account_email != self.runtime.settings.runtime_service_account:
                raise ValueError("Metadata caller identity changed")
            if not isinstance(credential.token, str) or not credential.token:
                raise ValueError("Metadata identity token is missing")
            with requests.Session() as session:
                response = session.post(
                    self.url + "/internal/onboarding",
                    headers={
                        "Authorization": "Bearer " + str(credential.token),
                        "X-EaZy-Caller-Token": str(credential.token),
                        "X-EaZy-User-Token": token,
                    },
                    json=body.model_dump(),
                    timeout=(2, 8),
                    allow_redirects=False,
                )
            if response.status_code == 200:
                return AccountResponse.model_validate(response.json())
            if response.status_code in {401, 403, 409, 422, 503}:
                error = response.json().get("error", {})
                code = error.get("code")
                if code in {
                    "INVALID_IDENTITY",
                    "EMAIL_NOT_VERIFIED",
                    "ROLE_LOCKED",
                    "ROLE_CONFLICT",
                    "EXISTING_ACCOUNT_REVIEW",
                    "REGISTRATION_INTENT_REQUIRED",
                    "ROLE_REMOVED",
                    "ONBOARDING_PENDING",
                }:
                    raise AppError(
                        code,
                        "Account onboarding could not be completed.",
                        response.status_code,
                        response.status_code == 503,
                    )
        except AppError:
            raise
        except Exception:
            pass
        raise AppError(
            "ONBOARDING_UNAVAILABLE",
            "Onboarding is unavailable. Check account status before retrying.",
            503,
            True,
        ) from None
