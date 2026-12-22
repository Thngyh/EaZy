"""Staging adapter boundaries. No provisioning, credentials files or Local fallback."""

from threading import RLock
from typing import Any
from uuid import uuid4

import firebase_admin
import google.auth
import requests
from google.auth.compute_engine.credentials import Credentials as RuntimeCredentials
from google.auth.impersonated_credentials import Credentials as ImpersonatedCredentials
from google.auth.transport.requests import Request
from google.cloud import firestore
from google.oauth2.credentials import Credentials as UserCredentials

from eazy.config import Settings
from eazy.domain import AppError
from eazy.firebase_identity import FirebaseIdentity
from eazy.management.firestore import FirestoreManagementRepository
from eazy.management.ports import Record
from eazy.telemetry.rtdb import RtdbProjection

SCOPES = (
    "https://www.googleapis.com/auth/cloud-platform",
    "https://www.googleapis.com/auth/firebase.database",
    "https://www.googleapis.com/auth/userinfo.email",
)


def configuration_changed() -> AppError:
    return AppError("CLOUD_CONFIGURATION_CHANGED", "Staging configuration is invalid.", 503)


class BoundedRequest(Request):
    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        kwargs["timeout"] = 5
        return super().__call__(*args, **kwargs)  # type: ignore[no-untyped-call]


class CloudRuntime:
    """Only the configured project's attached, dedicated runtime identity is supported."""

    def __init__(self, settings: Settings) -> None:
        settings.validate_profile()
        settings.assert_staging_environment()
        self.settings = settings.model_copy(deep=True)
        self.lock = RLock()
        self.session = requests.Session()
        self.request = BoundedRequest(session=self.session)
        try:
            credential, project = google.auth.default(scopes=SCOPES, request=self.request)
            if settings.spark_local:
                # Obtain short-lived credentials for only the configured staging service account.
                # User ADC is used solely as the source of impersonation, never for data access.
                if not isinstance(credential, UserCredentials) or project not in {
                    None,
                    settings.project_id,
                }:
                    raise ValueError("Spark staging requires local operator ADC")
                assert settings.runtime_service_account is not None
                credential = ImpersonatedCredentials(  # type: ignore[no-untyped-call]
                    source_credentials=credential,
                    target_principal=settings.runtime_service_account,
                    target_scopes=[*SCOPES, "https://www.googleapis.com/auth/firebase.messaging"],
                    lifetime=900,
                )
            elif not isinstance(credential, RuntimeCredentials) or project != settings.project_id:
                raise ValueError("Unsupported runtime identity")
            self.credentials = credential
            self.credentials.refresh(self.request)  # type: ignore[no-untyped-call]
            self._assert_identity()
        except Exception:
            self.session.close()
            raise AppError(
                "CLOUD_IDENTITY_UNAVAILABLE",
                "Configured runtime identity is unavailable.",
                503,
                True,
            ) from None

    def _assert_identity(self) -> None:
        if self.credentials.service_account_email != self.settings.runtime_service_account:
            raise configuration_changed()

    def assert_configuration(self, settings: Settings | None = None) -> None:
        try:
            self.settings.assert_staging_environment()
            if settings is not None:
                settings.validate_profile()
                if settings != self.settings:
                    raise ValueError("Adapters must share the selected runtime configuration")
            self._assert_identity()
        except ValueError:
            raise configuration_changed() from None

    def access_token(self) -> str:
        with self.lock:
            self.assert_configuration()
            try:
                if not self.credentials.valid:
                    self.credentials.refresh(self.request)  # type: ignore[no-untyped-call]
                self._assert_identity()
                token = self.credentials.token
                if not isinstance(token, str) or not token:
                    raise ValueError("Missing access token")
                return token
            except Exception:
                raise AppError(
                    "CLOUD_IDENTITY_UNAVAILABLE", "Runtime authorization is unavailable.", 503, True
                ) from None

    def close(self) -> None:
        self.session.close()


class CloudIdentityAdapter(FirebaseIdentity):
    unavailable_message = "Identity service is unavailable."

    def __init__(self, settings: Settings, runtime: CloudRuntime) -> None:
        runtime.assert_configuration(settings)
        self.runtime = runtime
        self.app = firebase_admin.initialize_app(
            credential=runtime.credentials,
            options={"projectId": settings.project_id, "httpTimeout": 5},
            name="eazy-staging-" + uuid4().hex,
        )

    def _assert_configuration(self) -> None:
        self.runtime.assert_configuration()


class CloudFirestoreRepository(FirestoreManagementRepository):
    """Reuse the Local repository's transaction/UnitOfWork implementation unchanged."""

    unavailable_message = "Data service is unavailable."

    def __init__(self, settings: Settings, runtime: CloudRuntime) -> None:
        runtime.assert_configuration(settings)
        self.runtime = runtime
        self.client = firestore.Client(project=settings.project_id, credentials=runtime.credentials)

    def _assert_configuration(self) -> None:
        self.runtime.assert_configuration()


class CloudRtdbProjection(RtdbProjection):
    """OAuth header authentication; reuse the same bounded sequence/ETag CAS algorithm."""

    def __init__(self, settings: Settings, runtime: CloudRuntime) -> None:
        runtime.assert_configuration(settings)
        self.runtime = runtime
        assert settings.database_url is not None
        self.base = settings.database_url
        self.params = {}  # The configured database URL selects the instance, never a guessed ns.

    def headers(self) -> dict[str, str]:
        return {"Authorization": "Bearer " + self.runtime.access_token()}

    def read(self, point_id: str, binding_id: str) -> Record | None:
        try:
            return super().read(point_id, binding_id)
        except AppError:
            raise
        except Exception:
            raise AppError(
                "PROJECTION_UNAVAILABLE", "Live projection is unavailable.", 503, True
            ) from None

    def advance(self, reading: Record) -> None:
        try:
            super().advance(reading)
        except AppError:
            raise
        except Exception:
            raise AppError(
                "PROJECTION_UNAVAILABLE", "Live projection is unavailable.", 503, True
            ) from None
