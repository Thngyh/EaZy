"""Read-only Firebase account adapter; no user-update/claims APIs in this module."""

import base64
import json
import time

from firebase_admin import auth

from eazy.accounts.models import AccountUser
from eazy.domain import AppError, Role, VerifiedIdentity
from eazy.firebase_identity import FirebaseIdentity


class FirebaseAccountReader:
    def __init__(self, identity: FirebaseIdentity) -> None:
        self.identity = identity

    def read_user(self, uid: str) -> AccountUser:
        self.identity._assert_configuration()
        try:
            user = auth.get_user(uid, app=self.identity.app)
            return AccountUser(
                uid=user.uid,
                email=user.email,
                email_verified=user.email_verified,
                disabled=user.disabled,
                claims=dict(user.custom_claims or {}),
                created_at=int(user.user_metadata.creation_timestamp / 1000),
            )
        except auth.UserNotFoundError:
            raise AppError("INVALID_IDENTITY", "Account is invalid.", 401) from None
        except AppError:
            raise
        except Exception:
            raise AppError(
                "IDENTITY_UNAVAILABLE", "Account lookup is unavailable.", 503, True
            ) from None


class VerifiedAccountRoles:
    """Business identity stays read-only and requires current verified email.

    Existing operator-provisioned roles remain stored unchanged. Unsupported roles
    still resolve to no application role, preserving the ordinary API's 403.
    """

    def __init__(self, users: FirebaseAccountReader) -> None:
        self.users = users

    def current_role(self, uid: str) -> Role | None:
        user = self.users.read_user(uid)
        if user.disabled:
            raise AppError("INVALID_IDENTITY", "Account is disabled.", 401)
        if not user.email or not user.email_verified:
            raise AppError("EMAIL_NOT_VERIFIED", "Verify your email before continuing.", 403)
        value = user.claims.get("eazy_role")
        return Role(value) if isinstance(value, str) and value in {"OWNER", "TENANT"} else None


class FirebaseAccountTokenVerifier:
    """Keep existing SDK crypto/project/revocation checks, then enforce exp.

    The pinned SDK deliberately skips JWT time validation in emulator mode. Only
    decode AFTER the exact token passed its existing verifier; this is not an
    alternative verifier, and never establishes identity from decoded claims.
    """

    def __init__(self, identity: FirebaseIdentity) -> None:
        self.identity = identity

    def verify(self, token: str) -> VerifiedIdentity:
        verified = self.identity.verify(token)
        try:
            payload = token.split(".")[1]
            claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
            expires = claims.get("exp")
            if type(expires) is not int or expires <= int(time.time()):
                raise ValueError("Missing or expired timestamp")
        except (ValueError, TypeError, IndexError, AttributeError):
            raise AppError(
                "INVALID_IDENTITY", "Firebase identity is invalid or expired.", 401
            ) from None
        return verified
