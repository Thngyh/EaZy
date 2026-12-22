"""Account/claim boundaries: no real project, credentials, mail or financial writes."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Event
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from management_support import MemoryRepository
from pydantic import ValidationError
from telemetry_support import MemoryProjection

from eazy.accounts.models import AccountUser, OnboardingRequest, ProfileUpdate
from eazy.accounts.service import AccountService, account_key
from eazy.accounts.worker import GoogleCallerVerifier, create_worker_app
from eazy.accounts.writer import OnboardingService
from eazy.config import Settings
from eazy.domain import AppError, Role, VerifiedIdentity
from eazy.main import create_app

EPOCH = 1_700_000_000
ACK = "ALL_UID_WRITERS_STOPPED_AND_DRAINED"


def body(role="OWNER", **changes):
    return OnboardingRequest.model_validate(
        {
            "username": "new_account",
            "phone": None,
            "role": role,
            "acknowledged": True,
            "legal_version": "draft-2026-11-24",
            **changes,
        }
    )


class Admin:
    def __init__(self):
        self.users = {
            uid: AccountUser(
                uid,
                uid + "@eazy.test",
                True,
                claims={"another_claim": {"retained": True}},
                created_at=EPOCH + 10,
            )
            for uid in ["new-a", "new-b"]
        }
        self.writes = []
        self.before_write = lambda: None
        self.after_write = lambda: None
        self.revoked = set()

    def verify(self, token):
        if token not in self.users or token in self.revoked:
            raise AppError("INVALID_IDENTITY", "Invalid identity.", 401)
        return VerifiedIdentity(token, EPOCH)

    def read_user(self, uid):
        return replace(self.users[uid], claims=dict(self.users[uid].claims))

    def current_role(self, uid):
        return self.users[uid].role

    def set_claims(self, uid, claims):
        self.writes.append((uid, dict(claims)))
        self.before_write()
        self.users[uid] = replace(self.users[uid], claims=dict(claims))
        self.after_write()


@pytest.fixture
def state():
    admin, repository = Admin(), MemoryRepository()
    worker = OnboardingService(admin, admin, repository, registration_epoch=EPOCH)
    return admin, repository, worker


def arrange_intent(admin, repository, uid="new-a", role="OWNER"):
    """Arrange a genuine unverified first intent before a positive onboarding test."""
    verified = admin.users[uid].email_verified
    admin.users[uid] = replace(admin.users[uid], email_verified=False)
    AccountService(admin, admin, repository).save_registration_draft(uid, body(role))
    admin.users[uid] = replace(admin.users[uid], email_verified=verified)


def expect_error(code, call, status=None):
    with pytest.raises(AppError) as exc:
        call()
    assert exc.value.code == code
    if status is not None:
        assert exc.value.status == status


@pytest.mark.parametrize("role", ["OWNER", "TENANT"])
def test_first_choice_and_repeat_are_idempotent_preserving_other_claims(state, role):
    admin, repository, worker = state
    arrange_intent(admin, repository, role=role)
    result = worker.onboard("new-a", body(role))
    assert result.role == Role(role)
    assert worker.onboard("new-a", body(role)).model_dump() == result.model_dump()
    assert len(admin.writes) == 1
    assert admin.users["new-a"].claims == {"another_claim": {"retained": True}, "eazy_role": role}
    key = account_key("new-a")
    assert repository.records["accountOnboarding", key]["state"] == "complete"
    assert repository.records["accountClaimLocks", key]["state"] == "released"
    assert {c for c, _ in repository.records} == {
        "accountOnboarding",
        "accountProfiles",
        "accountClaimLocks",
        "accountRegistrationDrafts",
    }
    other = "TENANT" if role == "OWNER" else "OWNER"
    expect_error("ROLE_LOCKED", lambda: worker.onboard("new-a", body(other)), 409)
    assert len(admin.writes) == 1


@pytest.mark.parametrize("value", ["invalid", "expired", ""])
def test_invalid_or_expired_identity_never_writes(state, value):
    admin, repository, worker = state
    expect_error("INVALID_IDENTITY", lambda: worker.onboard(value, body()), 401)
    assert not admin.writes and not repository.records


def test_current_email_and_disabled_state_override_stale_identity(state):
    admin, repository, worker = state
    admin.users["new-a"] = replace(admin.users["new-a"], email_verified=False)
    expect_error("EMAIL_NOT_VERIFIED", lambda: worker.onboard("new-a", body()), 403)
    assert not repository.records
    admin.users["new-a"] = replace(admin.users["new-a"], email_verified=True, disabled=True)
    expect_error("INVALID_IDENTITY", lambda: worker.onboard("new-a", body()), 401)
    assert not admin.writes


def test_existing_user_controlled_eligibility_and_no_duplicate_creation(state):
    admin, repository, worker = state
    admin.users["new-a"] = replace(admin.users["new-a"], created_at=EPOCH - 100)
    expect_error("EXISTING_ACCOUNT_REVIEW", lambda: worker.onboard("new-a", body()), 403)
    assert not admin.writes
    repository.records["accountEligibility", account_key("new-a")] = {"approved": True}
    assert worker.onboard("new-a", body()).role == Role.OWNER
    assert len(admin.users) == 2  # Backend never creates a Firebase account.


def test_pre_provisioned_accounts_cannot_reassign_or_repair_unsupported_roles(state):
    admin, repository, worker = state
    admin.users["new-a"] = replace(admin.users["new-a"], claims={"eazy_role": "OWNER", "x": 1})
    expect_error("ROLE_LOCKED", lambda: worker.onboard("new-a", body("TENANT")), 409)
    assert worker.onboard("new-a", body()).role == Role.OWNER
    assert not admin.writes
    admin.users["new-a"] = replace(admin.users["new-a"], claims={"x": 1})
    expect_error("ROLE_REMOVED", lambda: worker.onboard("new-a", body()), 403)
    assert not admin.writes
    admin.users["new-b"] = replace(admin.users["new-b"], claims={"eazy_role": "ADMIN"})
    expect_error("ROLE_CONFLICT", lambda: worker.onboard("new-b", body()), 409)


def test_same_uid_parallel_submissions_reserve_one_immutable_role(state):
    admin, repository, worker = state
    arrange_intent(admin, repository)
    entered, release = Event(), Event()

    def hold():
        entered.set()
        assert release.wait(5)

    admin.before_write = hold
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(worker.onboard, "new-a", body())
        assert entered.wait(5)
        try:
            expect_error("ROLE_LOCKED", lambda: worker.onboard("new-a", body("TENANT")), 409)
            expect_error("ONBOARDING_PENDING", lambda: worker.onboard("new-a", body()), 503)
            assert len(admin.writes) == 1
        finally:
            release.set()
        assert first.result(5).role == Role.OWNER
    assert worker.onboard("new-a", body()).role == Role.OWNER
    assert len(admin.writes) == 1


def test_unrelated_uid_is_not_held_behind_another_uid_auth_call(state):
    admin, repository, worker = state
    arrange_intent(admin, repository)
    arrange_intent(admin, repository, "new-b", "TENANT")
    entered, release = Event(), Event()

    def hold():
        if not entered.is_set():
            entered.set()
            assert release.wait(5)

    admin.before_write = hold
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(worker.onboard, "new-a", body())
        assert entered.wait(5)
        try:
            assert worker.onboard("new-b", body("TENANT")).role == Role.TENANT
        finally:
            release.set()
        assert first.result(5).role == Role.OWNER


@pytest.mark.parametrize("committed", [True, False])
def test_unknown_provider_outcome_requires_quiescent_reconciliation_not_a_lease(state, committed):
    admin, repository, worker = state
    arrange_intent(admin, repository)

    def lost():
        raise TimeoutError("sensitive provider error must not escape")

    if committed:
        admin.after_write = lost
    else:
        admin.before_write = lost
    expect_error("ONBOARDING_PENDING", lambda: worker.onboard("new-a", body()), 503)
    key = account_key("new-a")
    row = repository.records["accountOnboarding", key]
    assert row["state"] == "uncertain"
    assert repository.records["accountClaimLocks", key]["state"] == "held"
    expect_error("ONBOARDING_PENDING", lambda: worker.onboard("new-a", body()), 503)
    expect_error("ROLE_LOCKED", lambda: worker.onboard("new-a", body("TENANT")), 409)
    assert len(admin.writes) == 1
    with pytest.raises(ValueError):
        worker.reconcile_quiescent("new-a", row["attempt_id"], acknowledgement="old lock")
    expect_error(
        "RECONCILIATION_CONFLICT",
        lambda: worker.reconcile_quiescent(
            "new-a",
            "wrong-attempt",
            acknowledgement=ACK,
            retry_if_absent=True,
        ),
        409,
    )
    worker.reconcile_quiescent(
        "new-a", row["attempt_id"], acknowledgement=ACK, retry_if_absent=not committed
    )
    admin.before_write = admin.after_write = lambda: None
    if not committed:
        # A new approved unrelated claim is read again, never overwritten by a cached merge.
        admin.users["new-a"] = replace(admin.users["new-a"], claims={"new_claim": 7})
    assert worker.onboard("new-a", body()).role == Role.OWNER
    assert len(admin.writes) == (1 if committed else 2)
    if not committed:
        assert admin.users["new-a"].claims["new_claim"] == 7


def test_lost_database_finish_does_not_repeat_provider_side_effect(state):
    admin, repository, worker = state
    arrange_intent(admin, repository)
    original = repository.run
    calls = 0

    def run(operation):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise AppError("DATABASE_UNAVAILABLE", "Unavailable.", 503)
        return original(operation)

    repository.run = run
    expect_error("ONBOARDING_PENDING", lambda: worker.onboard("new-a", body()), 503)
    expect_error("ONBOARDING_PENDING", lambda: worker.onboard("new-a", body()), 503)
    assert len(admin.writes) == 1
    key = account_key("new-a")
    worker.reconcile_quiescent(
        "new-a", repository.records["accountOnboarding", key]["attempt_id"], acknowledgement=ACK
    )
    assert worker.onboard("new-a", body()).role == Role.OWNER
    assert len(admin.writes) == 1


def test_revocation_during_claim_write_denies_completion(state):
    admin, repository, worker = state
    arrange_intent(admin, repository)
    admin.after_write = lambda: admin.revoked.add("new-a")
    expect_error("INVALID_IDENTITY", lambda: worker.onboard("new-a", body()), 401)
    assert repository.records["accountOnboarding", account_key("new-a")]["state"] == "uncertain"
    assert len(admin.writes) == 1


def test_profile_is_self_only_versioned_and_not_firebase_user_update(state):
    admin, repository, worker = state
    service = AccountService(admin, admin, repository)
    initial = service.status("new-a")
    assert initial.role is None and not initial.onboarding_available
    saved = service.update_profile(
        "new-a",
        ProfileUpdate(
            username="profile_name",
            phone="+60123456789",
            revision=0,
            gender="PREFER_NOT_TO_SAY",
            birth_date="2000-01-02",
        ),
    )
    assert saved.revision == 1 and not saved.phone_verified
    assert saved.gender == "PREFER_NOT_TO_SAY" and saved.birth_date == "2000-01-02"
    assert service.status("new-b").birth_date is None
    expect_error(
        "PROFILE_CONFLICT",
        lambda: service.update_profile("new-a", ProfileUpdate(username="another_name", revision=0)),
        409,
    )
    assert service.status("new-b").username is None
    assert not admin.writes
    assert len(repository.records) == 1
    assert len(account_key("../../unsafe/uid")) == 64 and "/" not in account_key("../../unsafe/uid")


@pytest.mark.parametrize(
    "field,value",
    [
        ("username", "x"),
        ("username", "<script>"),
        ("username", "a" * 33),
        ("phone", "1234"),
        ("phone", "+0123456789"),
        ("role", "ADMIN"),
        ("role", "owner"),
        ("acknowledged", False),
        ("acknowledged", 1),
        ("legal_version", "invented-final-terms"),
        ("uid", "victim"),
        ("claims", {"admin": True}),
        ("password", "must-never-reach-backend"),
    ],
)
def test_invalid_or_extra_account_fields_are_rejected(field, value):
    with pytest.raises(ValidationError):
        body(**{field: value})


@pytest.mark.parametrize("field", ["role", "email", "uid", "password", "custom_claims"])
def test_profile_never_accepts_privilege_or_credential_updates(field):
    with pytest.raises(ValidationError):
        ProfileUpdate.model_validate(
            {"username": "profile_name", "revision": 0, field: "not-allowed"}
        )


def test_roleless_account_api_does_not_weaken_business_dependencies(state):
    admin, repository, _ = state
    service = AccountService(admin, admin, repository)
    app = create_app(
        Settings(_env_file=None, EAZY_ENV="test"),
        verifier=admin,
        identities=admin,
        management_repository=repository,
        telemetry_projection=MemoryProjection(),
        account_service=service,
    )
    with TestClient(app) as client:
        assert client.get("/api/v1/account").status_code == 401
        headers = {"Authorization": "Bearer new-a"}
        assert client.get("/api/v1/account", headers=headers).status_code == 200
        for path in ["/api/v1/me", "/api/v1/properties", "/api/v1/wallets/personal"]:
            assert client.get(path, headers=headers).status_code == 403
        assert (
            client.post(
                "/api/v1/account/onboarding", headers=headers, json=body().model_dump()
            ).status_code
            == 503
        )
        assert (
            client.patch(
                "/api/v1/account/profile",
                headers=headers,
                json={"username": "safe_name", "revision": 0, "role": "OWNER"},
            ).status_code
            == 422
        )
    assert not admin.writes


def test_private_worker_needs_google_caller_and_separate_firebase_identity(state):
    admin, repository, worker = state
    arrange_intent(admin, repository)

    class Caller:
        def verify(self, token):
            if token != "approved-api-caller":
                raise AppError("CALLER_DENIED", "Denied.", 403)

    with TestClient(create_worker_app(worker, Caller())) as client:
        assert client.post("/internal/onboarding", json=body().model_dump()).status_code == 403
        assert (
            client.post(
                "/internal/onboarding",
                headers={"Authorization": "Bearer new-a"},
                json=body().model_dump(),
            ).status_code
            == 403
        )
        headers = {
            "Authorization": "Bearer approved-api-caller",
            "X-EaZy-Caller-Token": "approved-api-caller",
        }
        assert (
            client.post(
                "/internal/onboarding", headers=headers, json=body().model_dump()
            ).status_code
            == 401
        )
        headers["X-EaZy-User-Token"] = "new-a"
        result = client.post("/internal/onboarding", headers=headers, json=body().model_dump())
        assert result.status_code == 200 and result.json()["role"] == "OWNER"
        assert result.headers["cache-control"] == "private, no-store"
        for path in ["/docs", "/redoc", "/openapi.json", "/api/v1/me", "/reconcile"]:
            assert client.get(path).status_code == 404
        assert (
            client.post("/internal/onboarding", headers=headers, content=b"x" * 65537).status_code
            == 413
        )
    assert len(admin.writes) == 1


@pytest.mark.parametrize(
    "claims",
    [
        {"email": "other@eazy-staging-4aca4.iam.gserviceaccount.com", "email_verified": True},
        {"email": "api@eazy-staging-4aca4.iam.gserviceaccount.com", "email_verified": False},
        {"email": "api@eazy-staging-4aca4.iam.gserviceaccount.com", "email_verified": "true"},
    ],
)
def test_worker_caller_cannot_spoof_verified_service_account(monkeypatch, claims):
    verify = Mock(return_value=claims)
    monkeypatch.setattr("eazy.accounts.worker.id_token.verify_oauth2_token", verify)
    verifier = GoogleCallerVerifier(
        "https://reviewed-worker.a.run.app", "api@eazy-staging-4aca4.iam.gserviceaccount.com"
    )
    expect_error("CALLER_DENIED", lambda: verifier.verify("not-a-user-token"), 403)
    assert verify.call_args.args[2] == "https://reviewed-worker.a.run.app"


def test_completion_between_initial_snapshot_and_reservation_is_not_false_revocation(state):
    admin, repository, worker = state
    initial_run = repository.run
    first = True

    def run(operation):
        nonlocal first
        if first:
            first = False
            # Another coordinated writer finished after the initial Auth snapshot.
            admin.users["new-a"] = replace(admin.users["new-a"], claims={"eazy_role": "OWNER"})
            repository.records["accountOnboarding", account_key("new-a")] = {
                "role": "OWNER",
                "state": "complete",
            }
        return initial_run(operation)

    repository.run = run
    assert worker.onboard("new-a", body()).role == Role.OWNER
    assert not admin.writes


def test_replayed_firestore_callback_never_replays_external_auth_write(state):
    from copy import deepcopy

    from management_support import MemoryUnit

    admin, repository, worker = state
    arrange_intent(admin, repository)
    original = repository.run
    first = True
    in_callback = False

    def run(operation):
        nonlocal first, in_callback
        try:
            in_callback = True
            if first:
                first = False
                operation(MemoryUnit(deepcopy(repository.records)))  # Discard an aborted attempt.
            return original(operation)
        finally:
            in_callback = False

    def assert_outside_transaction():
        assert not in_callback

    repository.run = run
    admin.before_write = assert_outside_transaction
    assert worker.onboard("new-a", body()).role == Role.OWNER
    assert len(admin.writes) == 1


def test_recovery_returns_reserved_choice_separately_from_authoritative_role(state):
    admin, repository, worker = state
    key = account_key("new-a")
    repository.records["accountOnboarding", key] = {
        "role": "OWNER",
        "state": "retryable",
        "attempt_id": "previous",
    }
    result = worker.status("new-a")
    assert result.role is None and result.reserved_role == Role.OWNER
    assert result.onboarding_state == "retryable"
    assert not admin.writes
