"""Strict intent timing with real Auth/Firestore; all identities are synthetic."""

import base64
import json
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from firebase_admin import auth
from test_account_emulators import (
    GateRepository,
    outcome,
    provider,
    runtime,  # noqa: F401
    sign_in,
)
from test_accounts import body

from eazy.accounts.firebase_reader import FirebaseAccountReader
from eazy.accounts.firebase_writer import FirebaseClaimsAdmin
from eazy.accounts.service import AccountService, account_key
from eazy.accounts.writer import OnboardingService
from eazy.domain import AppError
from eazy.main import create_app

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


def actor(fixture_context, *, verified=False):
    settings, identity, _, uids = fixture_context
    uid, password = uuid4().hex, "Intent-" + uuid4().hex + "9"
    email = uid + "@eazy.test"
    auth.create_user(
        uid=uid, email=email, password=password, email_verified=verified, app=identity.app
    )
    uids.append(uid)
    return uid, sign_in(settings, email, password)


@pytest.mark.parametrize("role", ["OWNER", "TENANT"])
@pytest.mark.parametrize("approved", [False, True])
def test_real_verified_fresh_missing_intent_and_late_creation_are_denied(runtime, role, approved):  # noqa: F811
    _, identity, database, _ = runtime
    uid, token = actor(runtime, verified=True)
    key = account_key(uid)
    if approved:
        database.client.collection("accountEligibility").document(key).create({"approved": True})
    epoch = int(time.time()) - 60
    service = AccountService(
        identity, FirebaseAccountReader(identity), database, registration_epoch=epoch
    )
    worker = OnboardingService(
        identity, FirebaseClaimsAdmin(identity), database, registration_epoch=epoch
    )
    assert outcome(lambda: service.save_registration_draft(token, body(role))) == (
        409,
        "REGISTRATION_INTENT_REQUIRED",
    )
    assert outcome(lambda: worker.onboard(token, body(role))) == (
        409,
        "REGISTRATION_INTENT_REQUIRED",
    )
    assert not auth.get_user(uid, app=identity.app).custom_claims
    for collection in [
        "accountRegistrationDrafts",
        "accountOnboarding",
        "accountProfiles",
        "accountClaimLocks",
    ]:
        assert not database.client.collection(collection).document(key).get().exists


def test_real_verification_during_pending_commit_never_authorizes_a_role(runtime):  # noqa: F811
    settings, identity, database, _ = runtime
    uid, token = actor(runtime)
    user = auth.get_user(uid, app=identity.app)
    assert (
        provider(
            settings, "sendOobCode", {"requestType": "VERIFY_EMAIL", "idToken": token}
        ).status_code
        == 200
    )
    from test_account_emulators import oob_code

    code = oob_code(settings, user.email, "VERIFY_EMAIL")
    run = database.run

    class RacingRepository:
        def run(self, operation):
            value = run(operation)
            if operation.__name__ == "save":
                assert provider(settings, "update", {"oobCode": code}).status_code == 200
            return value

    service = AccountService(identity, FirebaseAccountReader(identity), RacingRepository())
    assert outcome(lambda: service.save_registration_draft(token, body())) == (
        409,
        "REGISTRATION_INTENT_REQUIRED",
    )
    row = (
        database.client.collection("accountRegistrationDrafts")
        .document(account_key(uid))
        .get()
        .to_dict()
    )
    assert row["role"] == "OWNER" and row["intent_state"] == "operator_review"
    worker = OnboardingService(
        identity, FirebaseClaimsAdmin(identity), database, registration_epoch=int(time.time()) - 60
    )
    assert outcome(lambda: worker.onboard(token, body())) == (409, "REGISTRATION_INTENT_REQUIRED")
    assert not auth.get_user(uid, app=identity.app).custom_claims


@pytest.mark.parametrize("trial", range(2))
@pytest.mark.parametrize("conflicting", [False, True])
def test_real_bounded_parallel_first_intents(runtime, trial, conflicting):  # noqa: F811
    _, identity, database, _ = runtime
    uid, token = actor(runtime)
    service = AccountService(identity, FirebaseAccountReader(identity), GateRepository(database))
    roles = ["OWNER", "TENANT" if conflicting else "OWNER"]

    def choose(role):
        try:
            result = service.save_registration_draft(token, body(role))
            assert result.role is None and result.registration_intent_confirmed
            return 200, result.reserved_role.value
        except AppError as error:
            return error.status, error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(choose, roles))
    assert sorted(status for status, _ in result) == ([200, 409] if conflicting else [200, 200])
    row = (
        database.client.collection("accountRegistrationDrafts")
        .document(account_key(uid))
        .get()
        .to_dict()
    )
    assert row["intent_state"] == "confirmed" and row["role"] in roles
    assert not auth.get_user(uid, app=identity.app).custom_claims
    for collection in ["accountProfiles", "accountOnboarding", "accountClaimLocks"]:
        assert not database.client.collection(collection).document(account_key(uid)).get().exists
    print(
        {
            "trial": trial,
            "conflicting": conflicting,
            "outcomes": result,
            "intent_state": row["intent_state"],
        }
    )


def test_real_existing_role_needs_current_verified_email_not_a_stale_token(runtime):  # noqa: F811
    settings, identity, _, _ = runtime
    uid, token = actor(runtime)
    auth.set_custom_user_claims(uid, {"eazy_role": "OWNER", "retained": 9}, app=identity.app)
    with TestClient(create_app(settings)) as client:
        headers = {"Authorization": "Bearer " + token}
        status = client.get("/api/v1/account", headers=headers)
        assert status.status_code == 200
        assert status.json()["role"] == "OWNER"
        assert status.json()["onboarding_state"] == "verification_required"
        for path in ["/api/v1/me", "/api/v1/properties"]:
            denied = client.get(path, headers=headers)
            assert denied.status_code == 403
            assert denied.json()["error"]["code"] == "EMAIL_NOT_VERIFIED"
        auth.update_user(uid, email_verified=True, app=identity.app)
        assert client.get("/api/v1/me", headers=headers).json() == {"uid": uid, "role": "OWNER"}
        parts = token.split(".")
        claims = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
        claims["exp"] = 1
        parts[1] = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
        assert (
            client.get(
                "/api/v1/me", headers={"Authorization": "Bearer " + ".".join(parts)}
            ).status_code
            == 401
        )
        auth.update_user(uid, email_verified=False, app=identity.app)
        assert client.get("/api/v1/me", headers=headers).status_code == 403
    assert auth.get_user(uid, app=identity.app).custom_claims == {
        "eazy_role": "OWNER",
        "retained": 9,
    }
