"""No password, arbitrary UID, claims or role-update field crosses this API."""

import base64
import binascii
import os
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from eazy.domain import AppError, Role

LEGAL_DRAFT_VERSION = "draft-2026-11-24"
STAGING_PROJECT = "eazy-staging-4aca4"


def configured_registration_epoch() -> int:
    """An absent cutover permits no verified first-draft legacy exception."""
    value = os.environ.get("EAZY_ONBOARDING_REGISTRATION_EPOCH", "0")
    if not re.fullmatch(r"[0-9]{1,10}", value):
        raise ValueError("A valid registration cutover is required")
    return int(value)


class ProfileFields(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    username: str = Field(min_length=3, max_length=32)
    phone: str | None = Field(default=None, max_length=16)

    @field_validator("username")
    @classmethod
    def username_format(cls, value: str) -> str:
        if value != value.strip() or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9 _.'()/@-]{2,31}", value
        ):
            raise ValueError("Use 3–32 English letters, numbers, spaces or . _ ' - / ( ) @")
        return value

    @field_validator("phone")
    @classmethod
    def phone_format(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(r"\+[1-9][0-9]{7,14}", value):
            raise ValueError("Use an international number or leave it empty")
        return value


class OnboardingRequest(ProfileFields):
    # JSON role strings must map to exactly the existing enum, never arbitrary claims.
    role: Literal["OWNER", "TENANT"]
    acknowledged: Literal[True]
    legal_version: Literal["draft-2026-11-24"]

    @field_validator("acknowledged", mode="before")
    @classmethod
    def explicit_acknowledgement(cls, value: Any) -> bool:
        if value is not True:
            raise ValueError("An explicit boolean acknowledgement is required")
        return True


class ProfileUpdate(ProfileFields):
    revision: int = Field(ge=0, le=2**53 - 1)
    gender: Literal["FEMALE", "MALE", "PREFER_NOT_TO_SAY"] | None = None
    birth_date: str | None = None
    avatar: str | None = Field(default=None, max_length=400_000)

    @field_validator("birth_date")
    @classmethod
    def valid_birth_date(cls, value: str | None) -> str | None:
        if value is not None:
            parsed = date.fromisoformat(value)
            if parsed.isoformat() != value or parsed > date.today() or parsed.year < 1900:
                raise ValueError("Use a valid birth date")
        return value

    @field_validator("avatar")
    @classmethod
    def valid_avatar(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                content = base64.b64decode(value, validate=True)
            except (ValueError, binascii.Error) as error:
                raise ValueError("Invalid profile photo") from error
            if not content.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")):
                raise ValueError("Choose a JPEG or PNG photo")
        return value


class AccountResponse(BaseModel):
    uid: str
    email: str | None
    email_verified: bool
    role: Role | None
    reserved_role: Role | None = None
    username: str | None = None
    phone: str | None = None
    gender: str | None = None
    birth_date: str | None = None
    avatar: str | None = None
    revision: int = 0
    onboarding_state: str
    onboarding_available: bool = False
    legacy_onboarding_approved: bool = False
    registration_intent_confirmed: bool = False
    legal_version: str = LEGAL_DRAFT_VERSION
    phone_verified: Literal[False] = False


@dataclass(frozen=True)
class AccountUser:
    uid: str
    email: str | None = field(repr=False)
    email_verified: bool = False
    disabled: bool = False
    claims: dict[str, Any] = field(default_factory=dict, repr=False)
    created_at: int = 0

    @property
    def role(self) -> Role | None:
        if "eazy_role" not in self.claims:
            return None
        value = self.claims["eazy_role"]
        if not isinstance(value, str) or value not in {"OWNER", "TENANT"}:
            raise AppError("ROLE_CONFLICT", "Account role requires operator review.", 409)
        return Role(value)
