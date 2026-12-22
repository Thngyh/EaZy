"""F-01/F-08: first intent, authoritative timing and interrupted confirmation."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from management_support import MemoryRepository
from test_accounts import EPOCH, Admin, arrange_intent, body, expect_error

from eazy.accounts.service import AccountService, account_key
from eazy.accounts.writer import OnboardingService
from eazy.domain import AppError, Role


@pytest.fixture
def context():
    admin, repository = Admin(), MemoryRepository()
    service = AccountService(admin, admin, repository, registration_epoch=EPOCH)
    worker = OnboardingService(admin, admin, repository, registration_epoch=EPOCH)
    return admin, repository, service, worker


@pytest.mark.parametrize("role", ["OWNER", "TENANT"])
@pytest.mark.parametrize("approval", [None, True, "true"])
def test_fresh_missing_intent_never_writes_role_or_reservation(context, role, approval):
    admin, repository, _, worker = context
    if approval is not None:
        repository.records["accountEligibility", account_key("new-a")] = {"approved": approval}
    before = dict(repository.records)
    expect_error("REGISTRATION_INTENT_REQUIRED", lambda: worker.onboard("new-a", body(role)), 409)
    assert repository.records == before and admin.writes == []
    assert admin.users["new-a"].role is None


@pytest.mark.parametrize("role", ["OWNER", "TENANT"])
@pytest.mark.parametrize("approval", [None, True, "true"])
def test_verified_fresh_first_draft_is_denied_without_state(context, role, approval):
    admin, repository, service, _ = context
    if approval is not None:
        repository.records["accountEligibility", account_key("new-a")] = {"approved": approval}
    before = dict(repository.records)
    expect_error(
        "REGISTRATION_INTENT_REQUIRED",
        lambda: service.save_registration_draft("new-a", body(role)),
        409,
    )
    assert repository.records == before and not admin.writes


@pytest.mark.parametrize("state", [None, "pending", "operator_review", "invented"])
def test_unconfirmed_or_old_unattested_draft_cannot_authorize_fresh_claim(context, state):
    admin, repository, _, worker = context
    repository.records["accountRegistrationDrafts", account_key("new-a")] = {
        **body().model_dump(),
        "intent_state": state,
    }
    before = dict(repository.records)
    expect_error("REGISTRATION_INTENT_REQUIRED", lambda: worker.onboard("new-a", body()), 409)
    assert repository.records == before and not admin.writes


@pytest.mark.parametrize("role", ["OWNER", "TENANT"])
def test_confirmed_original_intent_is_idempotent_after_verification(context, role):
    admin, repository, service, worker = context
    admin.users["new-a"] = replace(admin.users["new-a"], email_verified=False)
    first = service.save_registration_draft("new-a", body(role))
    assert first.registration_intent_confirmed and first.role is None
    key = account_key("new-a")
    saved = dict(repository.records["accountRegistrationDrafts", key])
    assert saved["intent_state"] == "confirmed"
    assert saved["timing_policy"] == "pre_verification_v1"
    admin.users["new-a"] = replace(admin.users["new-a"], email_verified=True)
    assert service.save_registration_draft("new-a", body(role, username="changed_label"))
    assert repository.records["accountRegistrationDrafts", key] == saved
    other = "TENANT" if role == "OWNER" else "OWNER"
    expect_error("ROLE_LOCKED", lambda: service.save_registration_draft("new-a", body(other)), 409)
    assert worker.onboard("new-a", body(role)).role == Role(role)
    assert worker.onboard("new-a", body(role)).role == Role(role)
    assert len(admin.writes) == 1


@pytest.mark.parametrize("approval", [False, "true", 1, None])
def test_verified_legacy_late_intent_requires_strict_boolean_approval(context, approval):
    admin, repository, service, worker = context
    admin.users["new-a"] = replace(admin.users["new-a"], created_at=EPOCH - 1)
    repository.records["accountEligibility", account_key("new-a")] = {"approved": approval}
    before = dict(repository.records)
    expect_error(
        "REGISTRATION_INTENT_REQUIRED",
        lambda: service.save_registration_draft("new-a", body()),
        409,
    )
    expect_error("EXISTING_ACCOUNT_REVIEW", lambda: worker.onboard("new-a", body()), 403)
    assert repository.records == before and not admin.writes


def test_explicit_pre_epoch_legacy_exception_keeps_original_choice(context):
    admin, repository, service, worker = context
    admin.users["new-a"] = replace(admin.users["new-a"], created_at=EPOCH - 1)
    repository.records["accountEligibility", account_key("new-a")] = {"approved": True}
    assert service.save_registration_draft("new-a", body("TENANT")).registration_intent_confirmed
    expect_error("ROLE_LOCKED", lambda: worker.onboard("new-a", body("OWNER")), 409)
    assert worker.onboard("new-a", body("TENANT")).role == Role.TENANT
    assert len(admin.writes) == 1


def test_verification_racing_first_commit_is_conservatively_support_required(context):
    admin, repository, service, worker = context
    admin.users["new-a"] = replace(admin.users["new-a"], email_verified=False)
    run = repository.run

    def verify_after_commit(operation):
        result = run(operation)
        if operation.__name__ == "save":
            admin.users["new-a"] = replace(admin.users["new-a"], email_verified=True)
        return result

    repository.run = verify_after_commit
    expect_error(
        "REGISTRATION_INTENT_REQUIRED",
        lambda: service.save_registration_draft("new-a", body()),
        409,
    )
    key = account_key("new-a")
    assert repository.records["accountRegistrationDrafts", key]["intent_state"] == "operator_review"
    assert len(repository.records) == 1 and not admin.writes
    expect_error("REGISTRATION_INTENT_REQUIRED", lambda: worker.onboard("new-a", body()), 409)
    expect_error(
        "ROLE_LOCKED", lambda: service.save_registration_draft("new-a", body("TENANT")), 409
    )
    assert service.status("new-a").onboarding_state == "registration_intent_review"


@pytest.mark.parametrize("verified_before_retry", [False, True])
def test_lost_pending_commit_response_recovers_only_if_order_can_be_proved(
    context, verified_before_retry
):
    admin, repository, service, worker = context
    admin.users["new-a"] = replace(admin.users["new-a"], email_verified=False)
    run = repository.run

    def lost(operation):
        value = run(operation)
        if operation.__name__ == "save":
            raise AppError("DATABASE_UNAVAILABLE", "Response lost.", 503, True)
        return value

    repository.run = lost
    expect_error(
        "DATABASE_UNAVAILABLE", lambda: service.save_registration_draft("new-a", body()), 503
    )
    key = account_key("new-a")
    assert repository.records["accountRegistrationDrafts", key]["intent_state"] == "pending"
    repository.run = run
    admin.users["new-a"] = replace(admin.users["new-a"], email_verified=verified_before_retry)
    if verified_before_retry:
        expect_error(
            "REGISTRATION_INTENT_REQUIRED",
            lambda: service.save_registration_draft("new-a", body()),
            409,
        )
        expect_error("REGISTRATION_INTENT_REQUIRED", lambda: worker.onboard("new-a", body()), 409)
        assert not admin.writes
    else:
        assert service.save_registration_draft("new-a", body()).registration_intent_confirmed
        admin.users["new-a"] = replace(admin.users["new-a"], email_verified=True)
        assert worker.onboard("new-a", body()).role == Role.OWNER
    assert len(admin.users) == 2


def test_lost_confirmed_response_retrieves_original_choice_even_when_verified(context):
    admin, repository, service, _ = context
    arrange_intent(admin, repository)
    before = dict(repository.records)
    assert service.save_registration_draft("new-a", body()).registration_intent_confirmed
    assert repository.records == before and not admin.writes


@pytest.mark.parametrize("conflicting", [False, True])
def test_parallel_first_drafts_confirm_one_immutable_role(context, conflicting):
    admin, repository, service, _ = context
    admin.users["new-a"] = replace(admin.users["new-a"], email_verified=False)

    def choose(role):
        try:
            return service.save_registration_draft("new-a", body(role)).reserved_role.value
        except AppError as error:
            return error.code

    roles = ["OWNER", "TENANT" if conflicting else "OWNER"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(choose, roles))
    assert result.count("ROLE_LOCKED") == int(conflicting)
    assert len(repository.records) == 1 and not admin.writes
    assert service.status("new-a").registration_intent_confirmed


@pytest.mark.parametrize("change_at_commit", [False, True])
def test_email_identity_change_cannot_reuse_first_intent(context, change_at_commit):
    admin, repository, service, worker = context
    if change_at_commit:
        admin.users["new-a"] = replace(admin.users["new-a"], email_verified=False)
        run = repository.run

        def change(operation):
            result = run(operation)
            if operation.__name__ == "save":
                admin.users["new-a"] = replace(admin.users["new-a"], email="other@eazy.test")
            return result

        repository.run = change
        expect_error(
            "REGISTRATION_INTENT_REQUIRED",
            lambda: service.save_registration_draft("new-a", body()),
            409,
        )
        admin.users["new-a"] = replace(admin.users["new-a"], email_verified=True)
    else:
        arrange_intent(admin, repository)
        admin.users["new-a"] = replace(admin.users["new-a"], email="other@eazy.test")
    assert not service.status("new-a").registration_intent_confirmed
    expect_error("REGISTRATION_INTENT_REQUIRED", lambda: worker.onboard("new-a", body()), 409)
    assert not admin.writes and len(repository.records) == 1


def test_api_legacy_classification_cannot_override_the_workers_fresh_cutover(context):
    admin, repository, _, worker = context
    repository.records["accountEligibility", account_key("new-a")] = {"approved": True}
    differently_configured_api = AccountService(
        admin, admin, repository, registration_epoch=EPOCH + 3600
    )
    assert differently_configured_api.save_registration_draft(
        "new-a", body()
    ).registration_intent_confirmed
    assert (
        repository.records["accountRegistrationDrafts", account_key("new-a")]["timing_policy"]
        == "approved_legacy"
    )
    expect_error("REGISTRATION_INTENT_REQUIRED", lambda: worker.onboard("new-a", body()), 409)
    assert not admin.writes and len(repository.records) == 2


@pytest.mark.parametrize("state", ["retryable", "uncertain", "writing"])
def test_existing_history_retrieval_does_not_invent_a_draft_or_unlock(context, state):
    admin, repository, service, _ = context
    key = account_key("new-a")
    repository.records["accountOnboarding", key] = {"role": "OWNER", "state": state}
    repository.records["accountClaimLocks", key] = {"state": "held"}
    before = dict(repository.records)
    result = service.save_registration_draft("new-a", body())
    assert result.reserved_role == Role.OWNER and result.role is None
    assert result.onboarding_state == state and not result.registration_intent_confirmed
    assert repository.records == before and not admin.writes
    expect_error(
        "ROLE_LOCKED", lambda: service.save_registration_draft("new-a", body("TENANT")), 409
    )


@pytest.mark.parametrize("change", ["unverify", "email"])
def test_identity_changed_during_claim_write_never_reports_completed_onboarding(context, change):
    admin, repository, _, worker = context
    arrange_intent(admin, repository)

    def alter():
        admin.users["new-a"] = replace(
            admin.users["new-a"],
            **(
                {"email_verified": False}
                if change == "unverify"
                else {"email": "changed@eazy.test"}
            ),
        )

    admin.after_write = alter
    expect_error("ONBOARDING_PENDING", lambda: worker.onboard("new-a", body()), 503)
    key = account_key("new-a")
    assert len(admin.writes) == 1
    assert repository.records["accountOnboarding", key]["state"] == "uncertain"
    assert repository.records["accountClaimLocks", key]["state"] == "held"


def test_fresh_approval_never_exposes_the_legacy_role_selector(context):
    admin, repository, service, _ = context
    repository.records["accountEligibility", account_key("new-a")] = {"approved": True}
    assert not service.status("new-a").legacy_onboarding_approved
    admin.users["new-a"] = replace(admin.users["new-a"], created_at=EPOCH - 1)
    assert service.status("new-a").legacy_onboarding_approved
