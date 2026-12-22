"""Explicit emulator Firebase adapter; never uses application default credentials."""

import os
from typing import Any
from uuid import uuid4

import firebase_admin
from firebase_admin import auth, credentials
from google.auth.credentials import AnonymousCredentials

from eazy.config import Settings
from eazy.domain import AppError, Role, VerifiedIdentity


class EmulatorCredential(credentials.Base):  # type: ignore[misc]  # Firebase SDK is untyped.
    def get_credential(self) -> AnonymousCredentials:
        return AnonymousCredentials()  # type: ignore[no-untyped-call]  # Vendor constructor.


class FirebaseIdentity:
    """Token/current-role semantics shared by explicit Local and cloud adapters."""

    app: Any
    unavailable_message = "Local identity service is unavailable."

    def close(self) -> None:
        firebase_admin.delete_app(self.app)

    def _assert_configuration(self) -> None:
        raise NotImplementedError

    def verify(self, token: str) -> VerifiedIdentity:
        self._assert_configuration()
        try:
            claims: dict[str, Any] = auth.verify_id_token(token, app=self.app, check_revoked=True)
            uid = claims.get("uid")
            if not isinstance(uid, str) or not uid:
                raise ValueError("Missing UID")
            authenticated_at = claims.get("auth_time")
            return VerifiedIdentity(
                uid, authenticated_at if type(authenticated_at) is int else None
            )
        except (
            ValueError,
            auth.InvalidIdTokenError,
            auth.RevokedIdTokenError,
            auth.UserDisabledError,
        ):
            raise AppError(
                "INVALID_IDENTITY", "Firebase identity is invalid or expired.", 401
            ) from None
        except Exception:
            # SDK/network exceptions may contain tokens/URLs; never surface their text.
            raise AppError("IDENTITY_UNAVAILABLE", self.unavailable_message, 503, True) from None

    def current_role(self, uid: str) -> Role | None:
        self._assert_configuration()
        try:
            user = auth.get_user(uid, app=self.app)
            if user.disabled:
                raise AppError("INVALID_IDENTITY", "Account is disabled.", 401)
            role = (user.custom_claims or {}).get("eazy_role")
            return Role(role) if isinstance(role, str) and role in {"OWNER", "TENANT"} else None
        except auth.UserNotFoundError:
            raise AppError("INVALID_IDENTITY", "Firebase identity is invalid.", 401) from None
        except AppError:
            raise
        except Exception:
            raise AppError("IDENTITY_UNAVAILABLE", self.unavailable_message, 503, True) from None


class FirebaseIdentityAdapter(FirebaseIdentity):
    """Local only; never discovers cloud credentials."""

    def __init__(self, settings: Settings) -> None:
        self.auth_host = settings.local_hosts[0]
        os.environ["FIREBASE_AUTH_EMULATOR_HOST"] = self.auth_host
        self.app = firebase_admin.initialize_app(
            credential=EmulatorCredential(),
            options={"projectId": settings.project_id, "httpTimeout": 5},
            name="eazy-local-" + uuid4().hex,
        )

    def _assert_configuration(self) -> None:
        if os.environ.get("FIREBASE_AUTH_EMULATOR_HOST") != self.auth_host:
            raise AppError(
                "EMULATOR_CONFIGURATION_CHANGED", "Local identity configuration changed.", 503
            )
