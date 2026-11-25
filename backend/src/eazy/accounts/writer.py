"""Privileged-only role writer. NEVER composed into the ordinary API runtime.

Firebase claims have no CAS. All claims writers must share this non-expiring UID
lock. Unknown remote-write outcomes require quiescent operator reconciliation;
expiring a lease cannot fence an old Firebase request and would be unsafe.
"""

from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import uuid4

from eazy.accounts.models import AccountResponse, AccountUser, OnboardingRequest
from eazy.accounts.service import (
    AccountReader,
    AccountService,
    account_key,
    registration_email_key,
)
from eazy.accounts.transactions import reserve_account_intent
from eazy.domain import AppError, TokenVerifier
from eazy.management.ports import ManagementRepository, Record, UnitOfWork


class ClaimsAdmin(AccountReader, Protocol):
    def set_claims(self, uid: str, claims: dict[str, Any]) -> None: ...


def pending() -> AppError:
    return AppError(
        "ONBOARDING_PENDING",
        "Onboarding needs reconciliation. Check status or contact support.",
        503,
        True,
    )


class OnboardingService(AccountService):
    def __init__(
        self,
        verifier: TokenVerifier,
        admin: ClaimsAdmin,
        repository: ManagementRepository,
        *,
        registration_epoch: int,
    ) -> None:
        super().__init__(verifier, admin, repository, registration_epoch=registration_epoch)
        if registration_epoch <= 0:
            raise ValueError("A reviewed registration cutover is required")
        self.admin = admin
        self.registration_epoch = registration_epoch

    def eligible(self, user: AccountUser, eligibility: Record | None) -> bool:
        return user.created_at >= self.registration_epoch or (
            eligibility is not None and eligibility.get("approved") is True
        )

    def onboard(self, token: str, body: OnboardingRequest) -> AccountResponse:
        user = self.user(token)
        if not user.email or not user.email_verified:
            raise AppError("EMAIL_NOT_VERIFIED", "Verify your email before choosing a role.", 403)
        current = user.role
        if current is not None and current.value != body.role:
            raise AppError("ROLE_LOCKED", "An existing account role cannot be changed.", 409)
        key, attempt = account_key(user.uid), uuid4().hex
        requested_at = datetime.now(UTC).isoformat()

        def reserve(unit: UnitOfWork) -> bool:
            row = unit.get("accountOnboarding", key)
            lock = unit.get("accountClaimLocks", key)
            profile = unit.get("accountProfiles", key)
            eligibility = unit.get("accountEligibility", key)
            draft = unit.get("accountRegistrationDrafts", key)
            if draft is not None and draft.get("role") != body.role:
                raise AppError("ROLE_LOCKED", "The initial registration choice is immutable.", 409)
            if row is not None:
                if row["role"] != body.role:
                    raise AppError("ROLE_LOCKED", "The initial role choice is immutable.", 409)
                if row["state"] == "complete":
                    return (
                        False  # Recheck Auth outside the callback; initial snapshot may be stale.
                    )
                if row["state"] != "retryable":
                    raise pending()
            if lock is not None and lock.get("state") != "released":
                raise pending()
            if current is not None:
                # Preserve pre-provisioned identities and record their immutable provenance.
                value: Record = {
                    "role": body.role,
                    "state": "complete",
                    "source": "existing",
                    "requested_at": requested_at,
                }
                if row is None:
                    unit.create("accountOnboarding", key, value)
                else:
                    unit.put("accountOnboarding", key, value)
                return False
            if not self.eligible(user, eligibility):
                raise AppError(
                    "EXISTING_ACCOUNT_REVIEW", "This existing account needs operator approval.", 403
                )
            if row is None and not (
                draft is not None
                and draft.get("intent_state") == "confirmed"
                and draft.get("email_sha256") == registration_email_key(user)
                and draft.get("timing_policy") == "pre_verification_v1"
            ):
                legacy = (
                    user.created_at < self.registration_epoch
                    and eligibility is not None
                    and eligibility.get("approved") is True
                )
                if not legacy:
                    raise AppError(
                        "REGISTRATION_INTENT_REQUIRED",
                        "The original pre-verification choice is missing. Contact support.",
                        409,
                    )
            if profile is None:
                unit.create(
                    "accountProfiles",
                    key,
                    {
                        "username": body.username,
                        "phone": body.phone,
                        "revision": 1,
                    },
                )
            value = {
                "role": body.role,
                "state": "writing",
                "attempt_id": attempt,
                "acknowledged": True,
                "legal_version": body.legal_version,
                "legal_is_draft": True,
                "requested_at": requested_at,
            }
            if row is None:
                unit.create("accountOnboarding", key, value)
            else:
                # An operator-approved retry retains the original consent/provenance.
                unit.put(
                    "accountOnboarding", key, {**row, "state": "writing", "attempt_id": attempt}
                )
            lock_value = {"attempt_id": attempt, "state": "held", "purpose": "onboarding"}
            if lock is None:
                unit.create("accountClaimLocks", key, lock_value)
            else:
                unit.put("accountClaimLocks", key, lock_value)
            return True

        write = reserve_account_intent(self.repository, reserve)
        if not write:
            latest = self.user(token)
            if latest.role is None:
                raise AppError("ROLE_REMOVED", "Account requires operator review.", 403)
            if latest.role.value != body.role:
                raise AppError("ROLE_CONFLICT", "Account role changed; contact the operator.", 409)
            return self.response(latest)
        phase = "verification"
        try:
            # External Auth calls MUST be outside Firestore's retryable callback.
            latest = self.user(token)
            if not latest.email_verified or not latest.email:
                raise AppError("EMAIL_NOT_VERIFIED", "Email verification changed.", 403)
            if latest.role is not None:
                raise AppError("ROLE_CONFLICT", "Claims changed; operator review is required.", 409)
            if registration_email_key(latest) != registration_email_key(user):
                raise AppError(
                    "REGISTRATION_INTENT_REQUIRED", "Account email changed; contact support.", 409
                )
            claims = dict(latest.claims)
            claims["eazy_role"] = body.role
            phase = "claims_write"
            self.admin.set_claims(latest.uid, claims)
            phase = "confirmation"
            confirmed = self.user(token)
            if (
                confirmed.role is None
                or confirmed.role.value != body.role
                or not confirmed.email_verified
                or registration_email_key(confirmed) != registration_email_key(user)
            ):
                raise pending()
            phase = "finish"
            self._finish(key, attempt)
            return self.response(confirmed)
        except Exception as error:
            # Keep the lock on every ambiguous failure, including process/DB response loss.
            try:
                self._uncertain(key, attempt, phase)
            except Exception:
                pass  # Durable 'writing' already blocks a second writer; never unlock here.
            if isinstance(error, AppError) and error.status in {401, 403, 409}:
                raise
            raise pending() from None

    def _finish(self, key: str, attempt: str) -> None:
        confirmed_at = datetime.now(UTC).isoformat()

        def complete(unit: UnitOfWork) -> None:
            row = unit.get("accountOnboarding", key)
            lock = unit.get("accountClaimLocks", key)
            if row is None or lock is None or lock["attempt_id"] != attempt:
                raise pending()
            unit.put(
                "accountOnboarding", key, {**row, "state": "complete", "confirmed_at": confirmed_at}
            )
            unit.put("accountClaimLocks", key, {**lock, "state": "released"})

        self.repository.run(complete)

    def _uncertain(self, key: str, attempt: str, phase: str = "unknown") -> None:
        failed_at = datetime.now(UTC).isoformat()

        def mark(unit: UnitOfWork) -> None:
            row = unit.get("accountOnboarding", key)
            lock = unit.get("accountClaimLocks", key)
            if row is not None and lock is not None and lock["attempt_id"] == attempt:
                # A lost completion acknowledgement must not re-lock a committed release.
                if row["state"] != "complete":
                    unit.put(
                        "accountOnboarding",
                        key,
                        {
                            **row,
                            "state": "uncertain",
                            "failure_phase": phase,
                            "failed_at": failed_at,
                        },
                    )

        self.repository.run(mark)

    def reconcile_quiescent(
        self,
        uid: str,
        attempt: str,
        *,
        acknowledgement: str,
        retry_if_absent: bool = False,
    ) -> None:
        """Operator-only library call, NOT an HTTP route. Stop/drain ALL UID writers first.

        A Firestore lock/age alone cannot prove a remote Auth request has finished.
        The human quiescence assertion is an explicit future operational gate.
        """
        if acknowledgement != "ALL_UID_WRITERS_STOPPED_AND_DRAINED":
            raise ValueError("Independent quiescence evidence is required")
        user = self.admin.read_user(uid)
        if user.disabled:
            raise AppError("INVALID_IDENTITY", "Account is disabled.", 401)
        key = account_key(uid)
        reconciled_at = datetime.now(UTC).isoformat()

        def reconcile(unit: UnitOfWork) -> None:
            row = unit.get("accountOnboarding", key)
            lock = unit.get("accountClaimLocks", key)
            if (
                row is None
                or lock is None
                or lock["attempt_id"] != attempt
                or row["state"] not in {"writing", "uncertain"}
            ):
                raise AppError("RECONCILIATION_CONFLICT", "Reconciliation evidence changed.", 409)
            if user.role is not None and user.role.value == row["role"]:
                state = "complete"
            elif user.role is None and retry_if_absent:
                state = "retryable"
            else:
                raise AppError("ROLE_CONFLICT", "Do not overwrite existing claims.", 409)
            unit.put(
                "accountOnboarding", key, {**row, "state": state, "reconciled_at": reconciled_at}
            )
            unit.put("accountClaimLocks", key, {**lock, "state": "released"})

        self.repository.run(reconcile)
