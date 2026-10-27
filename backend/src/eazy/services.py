"""Application services depend only on domain values and repository ports."""

from eazy.domain import (
    AppError,
    IdentityRepository,
    Principal,
    Resource,
    ScopeRepository,
    TokenVerifier,
    VerifiedIdentity,
)


class AuthenticationService:
    def __init__(self, verifier: TokenVerifier, identities: IdentityRepository) -> None:
        self.verifier = verifier
        self.identities = identities

    def authenticate(self, token: str) -> Principal:
        verified = self.verifier.verify(token)
        uid = verified.uid if isinstance(verified, VerifiedIdentity) else verified
        role = self.identities.current_role(uid)
        if role is None:
            raise AppError("ACCOUNT_NOT_PROVISIONED", "Account has no supported role.", 403)
        return Principal(
            uid=uid,
            role=role,
            auth_time=verified.auth_time if isinstance(verified, VerifiedIdentity) else None,
        )


class AuthorizationService:
    def __init__(self, scopes: ScopeRepository) -> None:
        self.scopes = scopes

    def require_access(self, principal: Principal, resource: Resource) -> None:
        if not self.scopes.has_current_access(principal, resource):
            raise AppError("FORBIDDEN", "Resource access is not permitted.", 403)
