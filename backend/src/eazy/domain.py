"""Domain values and ports have no FastAPI or Firebase dependency."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class Role(StrEnum):
    OWNER = "OWNER"
    TENANT = "TENANT"


@dataclass(frozen=True)
class VerifiedIdentity:
    uid: str
    auth_time: int | None = None


@dataclass(frozen=True)
class Principal:
    uid: str
    role: Role
    auth_time: int | None = None


@dataclass(frozen=True)
class Resource:
    kind: str
    id: str


@dataclass
class AppError(Exception):
    code: str
    message: str
    status: int
    retryable: bool = False


class TokenVerifier(Protocol):
    def verify(self, token: str) -> str | VerifiedIdentity:
        """Return verified Firebase UID or raise a sanitized AppError."""
        ...


class IdentityRepository(Protocol):
    def current_role(self, uid: str) -> Role | None:
        """Read the current server-controlled single role; never trust client input."""
        ...


class ScopeRepository(Protocol):
    def has_current_access(self, principal: Principal, resource: Resource) -> bool:
        """Read current resource ownership/active membership on every call."""
        ...
