"""Authenticated self-only account boundary; contains no Firebase claim writer."""

import hashlib
from datetime import UTC, datetime
from typing import Protocol

from eazy.accounts.firebase_reader import FirebaseAccountTokenVerifier
from eazy.accounts.models import AccountResponse, AccountUser, OnboardingRequest, ProfileUpdate
from eazy.accounts.transactions import reserve_account_intent
from eazy.domain import AppError, Role, TokenVerifier, VerifiedIdentity
from eazy.firebase_identity import FirebaseIdentity
from eazy.management.ports import ManagementRepository, Record, UnitOfWork


def account_key(uid: str) -> str:
    # Firebase custom UIDs need not be valid single Firestore path components.
    return hashlib.sha256(uid.encode("utf-8")).hexdigest()


def registration_email_key(user: AccountUser) -> str:
    return hashlib.sha256((user.email or "").casefold().encode("utf-8")).hexdigest()


class AccountReader(Protocol):
    def read_user(self, uid: str) -> AccountUser: ...


class OnboardingGateway(Protocol):
    @property
    def available(self) -> bool: ...

    def submit(self, token: str, body: OnboardingRequest) -> AccountResponse: ...


class DisabledOnboarding:
    available = False

    def submit(self, token: str, body: OnboardingRequest) -> AccountResponse:
        raise AppError(
            "ONBOARDING_UNAVAILABLE",
            "Account onboarding is not enabled. Contact the operator.",
            503,
        )


class AccountService:
    def __init__(
        self,
        verifier: TokenVerifier,
        users: AccountReader,
        repository: ManagementRepository,
        onboarding: OnboardingGateway | None = None,
        *,
        registration_epoch: int = 0,
    ) -> None:
        self.verifier = (
            FirebaseAccountTokenVerifier(verifier)
            if isinstance(verifier, FirebaseIdentity)
            else verifier
        )
        self.users = users
        self.repository = repository
        self.onboarding = onboarding or DisabledOnboarding()
        self.registration_epoch = registration_epoch

    def user(self, token: str) -> AccountUser:
        verified = self.verifier.verify(token)
        uid = verified.uid if isinstance(verified, VerifiedIdentity) else verified
        user = self.users.read_user(uid)
        if user.uid != uid or user.disabled:
            raise AppError("INVALID_IDENTITY", "Account is invalid or disabled.", 401)
        return user

    def response(self, user: AccountUser) -> AccountResponse:
        def read(unit: UnitOfWork) -> tuple[Record, Record, Record, Record]:
            key = account_key(user.uid)
            return (
                unit.get("accountProfiles", key) or {},
                unit.get("accountOnboarding", key) or {},
                unit.get("accountRegistrationDrafts", key) or {},
                unit.get("accountEligibility", key) or {},
            )

        profile, onboarding, draft, eligibility = self.repository.run(read)
        role = user.role
        confirmed_intent = draft.get("intent_state") == "confirmed" and draft.get(
            "email_sha256"
        ) == registration_email_key(user)
        reserved = onboarding.get("role", draft.get("role"))
        if draft and onboarding and draft.get("role") != onboarding.get("role"):
            raise AppError("ACCOUNT_STATE_INVALID", "Account needs operator review.", 503)
        if reserved is not None and reserved not in {"OWNER", "TENANT"}:
            raise AppError("ACCOUNT_STATE_INVALID", "Account needs operator review.", 503)
        state = str(onboarding.get("state", "role_required"))
        if role is not None and not onboarding:
            state = "ready"  # Existing provisioned accounts keep their current business access.
        elif not user.email_verified and role is None:
            state = "verification_required"
        elif state == "complete":
            state = "ready" if role is not None and role.value == reserved else "operator_review"
        if role is None and not onboarding and draft:
            if not confirmed_intent:
                state = (
                    "registration_intent_pending"
                    if draft.get("intent_state") == "pending"
                    else "registration_intent_review"
                )
        if role is not None and not user.email_verified:
            state = "verification_required"
        return AccountResponse(
            uid=user.uid,
            email=user.email,
            email_verified=user.email_verified,
            role=role,
            reserved_role=Role(reserved) if reserved is not None else None,
            username=profile.get("username", draft.get("username")),
            phone=profile.get("phone", draft.get("phone")),
            gender=profile.get("gender"),
            birth_date=profile.get("birth_date"),
            avatar=profile.get("avatar"),
            revision=int(profile.get("revision", 0)),
            onboarding_state=state,
            onboarding_available=self.onboarding.available,
            legacy_onboarding_approved=(
                user.created_at < self.registration_epoch and eligibility.get("approved") is True
            ),
            registration_intent_confirmed=confirmed_intent,
        )

    def save_registration_draft(self, token: str, body: OnboardingRequest) -> AccountResponse:
        """Persist a self-only first choice, NEVER an Auth role or eligibility grant.

        Unverified identities may keep their original selection across verification
        and browser restarts. The privileged worker still enforces every eligibility,
        current-user and verified-email check before any Custom Claims write.
        """
        user = self.user(token)
        if user.role is not None:
            raise AppError("ROLE_LOCKED", "An existing account role cannot be changed.", 409)
        key = account_key(user.uid)
        requested_at = datetime.now(UTC).isoformat()

        def save(unit: UnitOfWork) -> bool:
            draft = unit.get("accountRegistrationDrafts", key)
            history = unit.get("accountOnboarding", key)
            lock = unit.get("accountClaimLocks", key)
            eligibility = unit.get("accountEligibility", key)
            for existing in [draft, history]:
                if existing and existing.get("role") != body.role:
                    raise AppError("ROLE_LOCKED", "The initial role choice is immutable.", 409)
            if draft or history:
                # Resume an interrupted confirmation without replacing the choice.
                return bool(draft and draft.get("intent_state") == "pending")
            if lock and lock.get("state") != "released":
                raise AppError("ONBOARDING_PENDING", "Account needs reconciliation.", 503, True)
            legacy = (
                user.created_at < self.registration_epoch
                and eligibility is not None
                and eligibility.get("approved") is True
            )
            if user.email_verified and not legacy:
                raise AppError(
                    "REGISTRATION_INTENT_REQUIRED",
                    "The original pre-verification choice is missing. Contact support.",
                    409,
                )
            unit.create(
                "accountRegistrationDrafts",
                key,
                {
                    **body.model_dump(),
                    "legal_is_draft": True,
                    "requested_at": requested_at,
                    "intent_state": "confirmed" if legacy else "pending",
                    "timing_policy": "approved_legacy" if legacy else "pre_verification_v1",
                    "email_sha256": registration_email_key(user),
                },
            )
            return not legacy

        needs_confirmation = reserve_account_intent(self.repository, save)
        if needs_confirmation:
            # Auth and Firestore have no cross-service transaction. First commit the
            # immutable choice, THEN read authoritative Auth, THEN confirm it. An
            # observed unverified user after the durable commit proves the order.
            # Verification racing the commit is conservatively support-required.
            # Never expose a pending record to the privileged writer as valid intent.
            after_commit = self.user(token)

            def confirm(unit: UnitOfWork) -> None:
                draft = unit.get("accountRegistrationDrafts", key)
                if draft is None or draft.get("role") != body.role:
                    raise AppError("ROLE_LOCKED", "The initial choice cannot change.", 409)
                if draft.get("intent_state") != "pending":
                    return  # A concurrent valid confirmation or review wins permanently.
                valid = (
                    bool(after_commit.email)
                    and not after_commit.email_verified
                    and after_commit.role is None
                    and draft.get("email_sha256") == registration_email_key(after_commit)
                )
                unit.put(
                    "accountRegistrationDrafts",
                    key,
                    {**draft, "intent_state": "confirmed" if valid else "operator_review"},
                )

            reserve_account_intent(self.repository, confirm)
        result = self.response(self.user(token))
        if not result.registration_intent_confirmed and (
            needs_confirmation
            or result.onboarding_state
            in {"registration_intent_pending", "registration_intent_review"}
        ):
            raise AppError(
                "REGISTRATION_INTENT_REQUIRED",
                "Registration timing needs operator review. Contact support.",
                409,
            )
        return result

    def status(self, token: str) -> AccountResponse:
        return self.response(self.user(token))

    def update_profile(self, token: str, body: ProfileUpdate) -> AccountResponse:
        user = self.user(token)
        if not user.email_verified or not user.email:
            raise AppError("EMAIL_NOT_VERIFIED", "Verify your email before saving a profile.", 403)
        _ = user.role  # An unsupported role must not be silently repaired.
        key = account_key(user.uid)

        def update(unit: UnitOfWork) -> None:
            existing = unit.get("accountProfiles", key)
            revision = int((existing or {}).get("revision", 0))
            if revision != body.revision:
                raise AppError("PROFILE_CONFLICT", "Profile changed. Reload before saving.", 409)
            value = {
                **(existing or {}),
                **body.model_dump(exclude_unset=True, exclude={"revision"}),
                "revision": revision + 1,
            }
            if existing is None:
                unit.create("accountProfiles", key, value)
            else:
                unit.put("accountProfiles", key, value)

        self.repository.run(update)
        return self.response(self.user(token))

    def onboard(self, token: str, body: OnboardingRequest) -> AccountResponse:
        user = self.user(token)  # Verify/revocation/current-user checks before forwarding.
        if not user.email or not user.email_verified:
            raise AppError("EMAIL_NOT_VERIFIED", "Verify your email before choosing a role.", 403)
        if user.role is not None and user.role.value != body.role:
            raise AppError("ROLE_LOCKED", "An existing account role cannot be changed.", 409)
        response = self.onboarding.submit(token, body)
        if response.uid != user.uid or response.role is None or response.role.value != body.role:
            raise AppError("ONBOARDING_UNAVAILABLE", "Worker identity response is invalid.", 503)
        return response
