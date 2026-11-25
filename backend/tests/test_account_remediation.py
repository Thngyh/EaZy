"""Registration intent is durable, self-only, immutable and never an Auth grant."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from management_support import MemoryRepository
from pydantic import ValidationError
from test_accounts import EPOCH, Admin, body, expect_error

from eazy.accounts.models import ProfileUpdate
from eazy.accounts.service import AccountService, account_key
from eazy.accounts.transactions import reserve_account_intent
from eazy.accounts.writer import OnboardingService
from eazy.config import Settings
from eazy.domain import Role
from eazy.main import create_app


@pytest.fixture
def candidate():
    admin, repository = Admin(), MemoryRepository()
    for uid in admin.users:
        admin.users[uid] = replace(admin.users[uid], email_verified=False)
    service = AccountService(admin, admin, repository, registration_epoch=EPOCH)
    worker = OnboardingService(admin, admin, repository, registration_epoch=EPOCH)
    return admin, repository, service, worker


def test_unverified_registration_choice_survives_new_service_and_cannot_switch(candidate):
    admin, repository, service, worker = candidate
    admin.users["new-a"] = replace(admin.users["new-a"], email_verified=False)
    first = service.save_registration_draft("new-a", body("OWNER"))
    assert first.role is None and first.reserved_role == Role.OWNER
    assert first.onboarding_state == "verification_required"
    recovered = AccountService(admin, admin, repository).status("new-a")
    assert recovered == first
    assert not admin.writes
    expect_error(
        "ROLE_LOCKED", lambda: service.save_registration_draft("new-a", body("TENANT")), 409
    )
    expect_error("EMAIL_NOT_VERIFIED", lambda: worker.onboard("new-a", body("OWNER")), 403)
    assert service.status("new-b").reserved_role is None
    admin.users["new-a"] = replace(admin.users["new-a"], email_verified=True)
    expect_error("ROLE_LOCKED", lambda: worker.onboard("new-a", body("TENANT")), 409)
    assert worker.onboard("new-a", body("OWNER")).role == Role.OWNER
    assert len(admin.writes) == 1
    expect_error(
        "ROLE_LOCKED", lambda: service.save_registration_draft("new-a", body("OWNER")), 409
    )


def test_response_loss_repeats_cannot_overwrite_initial_profile_or_choice(candidate):
    admin, repository, service, _ = candidate
    service.save_registration_draft("new-a", body("OWNER"))
    before = dict(repository.records["accountRegistrationDrafts", account_key("new-a")])
    service.save_registration_draft("new-a", body("OWNER", username="different_name"))
    assert repository.records["accountRegistrationDrafts", account_key("new-a")] == before
    assert not admin.writes


def test_simultaneous_different_drafts_keep_exactly_one_choice(candidate):
    _, repository, service, _ = candidate

    def choose(role):
        try:
            return service.save_registration_draft("new-a", body(role)).reserved_role.value
        except Exception as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(choose, ["OWNER", "TENANT"]))
    assert results.count("ROLE_LOCKED") == 1
    assert len(repository.records) == 1


@pytest.mark.parametrize("created", [0, EPOCH - 1])
def test_generic_legacy_draft_does_not_create_eligibility(candidate, created):
    admin, repository, service, worker = candidate
    admin.users["new-a"] = replace(admin.users["new-a"], created_at=created)
    assert (
        service.save_registration_draft("new-a", body("TENANT")).legacy_onboarding_approved is False
    )
    admin.users["new-a"] = replace(admin.users["new-a"], email_verified=True)
    expect_error("EXISTING_ACCOUNT_REVIEW", lambda: worker.onboard("new-a", body("TENANT")), 403)
    key = account_key("new-a")
    assert ("accountEligibility", key) not in repository.records
    repository.records["accountEligibility", key] = {"approved": "true"}
    expect_error("EXISTING_ACCOUNT_REVIEW", lambda: worker.onboard("new-a", body("TENANT")), 403)
    repository.records["accountEligibility", key] = {"approved": True}
    assert service.status("new-a").legacy_onboarding_approved is True
    expect_error("ROLE_LOCKED", lambda: worker.onboard("new-a", body("OWNER")), 409)
    assert worker.onboard("new-a", body("TENANT")).role == Role.TENANT


def test_draft_api_rejects_forged_fields_revocation_and_anonymous_access(candidate):
    admin, _, service, _ = candidate
    with TestClient(
        create_app(Settings(_env_file=None, EAZY_ENV="test"), account_service=service)
    ) as client:
        path = "/api/v1/account/registration-draft"
        headers = {"Authorization": "Bearer new-a"}
        assert client.post(path, json=body().model_dump()).status_code == 401
        for field in [
            "uid",
            "claims",
            "approved",
            "eazy_role",
            "email",
            "password",
            "intent_state",
            "timing_policy",
            "email_sha256",
        ]:
            assert (
                client.post(
                    path, headers=headers, json={**body().model_dump(), field: "forged"}
                ).status_code
                == 422
            )
        admin.revoked.add("new-a")
        assert client.post(path, headers=headers, json=body().model_dump()).status_code == 401


def test_draft_uses_existing_cors_methods_and_never_changes_auth(candidate):
    admin, _, service, _ = candidate
    config = Settings(_env_file=None, EAZY_ENV="test", EAZY_WEB_ORIGINS="http://localhost:8080")
    with TestClient(create_app(config, account_service=service)) as client:
        path = "/api/v1/account/registration-draft"
        headers = {
            "Origin": "http://localhost:8080",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        }
        response = client.options(path, headers=headers)
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == "http://localhost:8080"
        assert (
            client.options(
                path, headers={**headers, "Origin": "https://unapproved.invalid"}
            ).status_code
            == 400
        )
        response = client.post(
            path,
            headers={"Authorization": "Bearer new-a", "Origin": "http://localhost:8080"},
            json=body().model_dump(),
        )
        assert response.status_code == 200 and response.json()["reserved_role"] == "OWNER"
        assert response.json()["role"] is None and not admin.writes


@pytest.mark.parametrize(
    "name",
    [
        "Nur Aisyah binti Ahmad",
        "S. Kumar A/L Raj",
        "Anne-Marie O'Connor",
        "Ali @ Abdullah",
        "Lee (Ahmad)",
        "old_profile-9",
    ],
)
def test_english_display_names_and_common_punctuation(name):
    assert ProfileUpdate(username=name, revision=0).username == name


@pytest.mark.parametrize(
    "name",
    [
        "王小明",
        "அருண்",
        "عائشة",
        " Ali",
        "Ali ",
        "Ali\nAhmad",
        "Ali\u202eAhmad",
        "Ali\u200bAhmad",
        "<script>",
        "a" * 33,
        "ab",
        "...",
    ],
)
def test_display_name_rejects_unapproved_characters_controls_and_limits(name):
    with pytest.raises(ValidationError):
        ProfileUpdate(username=name, revision=0)


def test_account_retry_backoff_keeps_repository_budget_and_precedes_every_replayed_read(
    monkeypatch,
):
    events = []
    monkeypatch.setattr(
        "eazy.accounts.transactions.uniform",
        lambda low, high: events.append(("bounds", low, high)) or high,
    )
    monkeypatch.setattr(
        "eazy.accounts.transactions.sleep", lambda delay: events.append(("pause", delay))
    )

    class Repository:
        def run(self, operation):
            for _ in range(5):
                operation(None)  # Simulate the existing SDK replay, not a new outer retry.
            return "confirmed"

    def read(unit):
        events.append(("read",))

    assert reserve_account_intent(Repository(), read) == "confirmed"
    assert events[0] == ("read",)
    assert [e[1] for e in events if e[0] == "pause"] == [0.05, 0.1, 0.2, 0.4]
    assert sum(e[1] for e in events if e[0] == "pause") == 0.75
    assert len([e for e in events if e[0] == "read"]) == 5


def test_account_reservation_error_propagates_without_outer_retry(monkeypatch):
    from eazy.domain import AppError

    pauses = []
    monkeypatch.setattr("eazy.accounts.transactions.sleep", pauses.append)

    class Repository:
        calls = 0

        def run(self, operation):
            self.calls += 1
            raise AppError("DATABASE_UNAVAILABLE", "Uncertain transaction.", 503)

    repository = Repository()
    expect_error(
        "DATABASE_UNAVAILABLE", lambda: reserve_account_intent(repository, lambda unit: None), 503
    )
    assert repository.calls == 1 and pauses == []
