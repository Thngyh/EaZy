"""Real Auth + Firestore protocol tests, demo-only; no live project or actual mail."""

import base64
import hashlib
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, Event, Lock
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from firebase_admin import auth
from test_accounts import ACK, body

from eazy.accounts.firebase_reader import FirebaseAccountReader
from eazy.accounts.firebase_writer import FirebaseClaimsAdmin
from eazy.accounts.service import AccountService, account_key
from eazy.accounts.writer import OnboardingService
from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.firebase_identity import FirebaseIdentityAdapter
from eazy.main import create_app
from eazy.management.firestore import FirestoreManagementRepository
from eazy.management.service import ManagementService

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


@pytest.fixture
def runtime(request):
    settings = Settings(_env_file=None, EAZY_ENV="test")
    assert settings.project_id == "demo-eazy-local"
    identity = FirebaseIdentityAdapter(settings)
    database = FirestoreManagementRepository(settings)
    uids = []
    try:
        yield settings, identity, database, uids
    finally:
        # Capture synthetic state even when an assertion fails, before deletion.
        evidence = os.environ.get("EAZY_ACCOUNT_EVIDENCE_DIR")
        if evidence:
            folder = Path(evidence).resolve()
            assert folder.is_relative_to(Path("/tmp"))
            folder.mkdir(parents=True, exist_ok=True)
            snapshots = []
            for uid in uids:
                user = auth.get_user(uid, app=identity.app)
                snapshots.append(
                    {
                        "uid_sha256": hashlib.sha256(uid.encode()).hexdigest(),
                        "auth": {
                            "claims": user.custom_claims,
                            "verified": user.email_verified,
                            "disabled": user.disabled,
                        },
                        "firestore": {
                            collection: database.client.collection(collection)
                            .document(account_key(uid))
                            .get()
                            .to_dict()
                            for collection in [
                                "accountProfiles",
                                "accountOnboarding",
                                "accountClaimLocks",
                                "accountEligibility",
                                "accountRegistrationDrafts",
                            ]
                        },
                    }
                )
            name = "".join(c if c.isalnum() or c in "-_" else "_" for c in request.node.name)
            path = folder / (name + "-pre-cleanup.json")
            path.write_text(json.dumps(snapshots, indent=2) + "\n")
            path.chmod(0o600)
        for uid in uids:
            for collection in [
                "accountProfiles",
                "accountOnboarding",
                "accountClaimLocks",
                "accountEligibility",
                "accountRegistrationDrafts",
            ]:
                database.client.collection(collection).document(account_key(uid)).delete()
            auth.delete_user(uid, app=identity.app)
        database.close()
        identity.close()


def provider(settings, path, data):
    return httpx.post(
        f"http://{settings.auth_host}/identitytoolkit.googleapis.com/v1/accounts:{path}",
        params={"key": "demo-api-key"},
        json=data,
        timeout=10,
    )


def sign_in(settings, email, password):
    result = provider(
        settings,
        "signInWithPassword",
        {
            "email": email,
            "password": password,
            "returnSecureToken": True,
        },
    )
    assert result.status_code == 200
    return result.json()["idToken"]


def oob_code(settings, email, kind):
    response = httpx.get(
        f"http://{settings.auth_host}/emulator/v1/projects/{settings.project_id}/oobCodes",
        timeout=10,
    )
    assert response.status_code == 200
    matches = [
        item
        for item in response.json()["oobCodes"]
        if item["email"] == email and item["requestType"] == kind
    ]
    assert matches
    return matches[-1]["oobCode"]


def outcome(function):
    try:
        result = function()
        return 200, result.role.value
    except AppError as error:
        return error.status, error.code


@pytest.mark.parametrize("role", ["OWNER", "TENANT"])
def test_real_registration_verification_recovery_and_scope(runtime, role):
    settings, identity, database, uids = runtime
    email, password = uuid4().hex + "@eazy.test", "Strong-" + uuid4().hex + "9"
    weak = provider(
        settings, "signUp", {"email": email, "password": "12345", "returnSecureToken": True}
    )
    assert weak.status_code == 400
    registered = provider(
        settings, "signUp", {"email": email, "password": password, "returnSecureToken": True}
    )
    assert registered.status_code == 200
    uid, token = registered.json()["localId"], registered.json()["idToken"]
    uids.append(uid)
    duplicate = provider(
        settings, "signUp", {"email": email, "password": password, "returnSecureToken": True}
    )
    assert duplicate.status_code == 400 and duplicate.json()["error"]["message"] == "EMAIL_EXISTS"
    worker = OnboardingService(
        identity, FirebaseClaimsAdmin(identity), database, registration_epoch=int(time.time()) - 60
    )
    assert outcome(lambda: worker.onboard(token, body(role)))[0] == 403
    accounts = AccountService(identity, FirebaseAccountReader(identity), database)
    draft = accounts.save_registration_draft(token, body(role))
    assert draft.role is None and draft.reserved_role.value == role
    other_role = "TENANT" if role == "OWNER" else "OWNER"
    assert outcome(lambda: accounts.save_registration_draft(token, body(other_role)))[0] == 409
    with TestClient(create_app(settings, account_service=accounts)) as client:
        headers = {"Authorization": "Bearer " + token}
        persisted = client.post(
            "/api/v1/account/registration-draft", headers=headers, json=body(role).model_dump()
        )
        assert persisted.status_code == 200 and persisted.json()["reserved_role"] == role
        assert persisted.json()["role"] is None
        assert client.get("/api/v1/account", headers=headers).json()["email_verified"] is False
        assert client.get("/api/v1/me", headers=headers).status_code == 403
        assert (
            provider(
                settings, "sendOobCode", {"requestType": "VERIFY_EMAIL", "idToken": token}
            ).status_code
            == 200
        )
        code = oob_code(settings, email, "VERIFY_EMAIL")
        assert provider(settings, "update", {"oobCode": code}).status_code == 200
        assert worker.onboard(token, body(role)).role == Role(role)
        assert worker.onboard(token, body(role)).role == Role(role)
        assert client.get("/api/v1/me", headers=headers).json() == {"uid": uid, "role": role}
        assert (
            client.patch(
                "/api/v1/account/profile",
                headers=headers,
                json={"username": "saved_profile", "phone": None, "revision": 1},
            ).status_code
            == 200
        )
        # Direct Auth client cannot write the profile, role provenance or eligibility.
        for collection in [
            "accountProfiles",
            "accountOnboarding",
            "accountEligibility",
            "accountClaimLocks",
            "accountRegistrationDrafts",
        ]:
            url = f"http://{settings.firestore_host}/v1/projects/{settings.project_id}/databases/(default)/documents/{collection}/{account_key(uid)}"
            assert httpx.patch(url, headers=headers, json={}, timeout=10).status_code == 403
        assert (
            client.get("/api/v1/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
        )
        pieces = token.split(".")
        claims = json.loads(base64.urlsafe_b64decode(pieces[1] + "=" * (-len(pieces[1]) % 4)))
        claims["exp"] = 1
        pieces[1] = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
        assert (
            client.get(
                "/api/v1/account", headers={"Authorization": "Bearer " + ".".join(pieces)}
            ).status_code
            == 401
        )
    refreshed = sign_in(settings, email, password)
    assert (
        auth.verify_id_token(refreshed, app=identity.app, check_revoked=True)["eazy_role"] == role
    )
    assert (
        provider(
            settings, "sendOobCode", {"requestType": "PASSWORD_RESET", "email": email}
        ).status_code
        == 200
    )
    reset_code = oob_code(settings, email, "PASSWORD_RESET")
    new_password = "Recovered-" + uuid4().hex + "7"
    assert provider(settings, "resetPassword", {"oobCode": "invalid-or-expired"}).status_code == 400
    assert (
        provider(
            settings, "resetPassword", {"oobCode": reset_code, "newPassword": new_password}
        ).status_code
        == 200
    )
    assert (
        provider(
            settings, "resetPassword", {"oobCode": reset_code, "newPassword": new_password}
        ).status_code
        == 400
    )
    assert (
        provider(
            settings,
            "signInWithPassword",
            {"email": email, "password": password, "returnSecureToken": True},
        ).status_code
        == 400
    )
    recovered = sign_in(settings, email, new_password)
    assert accounts.status(recovered).role == Role(role)
    # Role does not grant another user's property/tenancy scope.
    other_property = ManagementService(database).create_property(
        Principal("synthetic-other-owner", Role.OWNER),
        {"name": "Other owner fixture", "address": "", "description": ""},
    )
    try:
        with TestClient(create_app(settings, account_service=accounts)) as client:
            headers = {"Authorization": "Bearer " + recovered}
            assert client.get(
                "/api/v1/properties/" + other_property["id"], headers=headers
            ).status_code in {403, 404}
    finally:
        database.client.collection("properties").document(other_property["id"]).delete()
    assert (
        database.client.collection("accountOnboarding")
        .document(account_key(uid))
        .get()
        .to_dict()["role"]
        == role
    )


class GateRepository:
    def __init__(self, database):
        self.database, self.barrier, self.lock, self.calls = database, Barrier(2), Lock(), 0

    def run(self, operation):
        with self.lock:
            self.calls += 1
            wait = self.calls <= 2
        if wait:
            self.barrier.wait(10)
        return self.database.run(operation)


class CountingAdmin(FirebaseClaimsAdmin):
    def __init__(self, identity):
        super().__init__(identity)
        self.calls, self.lock = 0, Lock()

    def set_claims(self, uid, claims):
        with self.lock:
            self.calls += 1
        super().set_claims(uid, claims)


@pytest.mark.parametrize("trial", range(3))
@pytest.mark.parametrize("conflicting", [False, True])
def test_real_concurrent_onboarding_fixed_six_independent_trials(runtime, trial, conflicting):
    settings, identity, database, uids = runtime
    uid, password = uuid4().hex, "Concurrent-" + uuid4().hex + "7"
    email = uid + "@eazy.test"
    auth.create_user(
        uid=uid, email=email, password=password, email_verified=False, app=identity.app
    )
    uids.append(uid)
    auth.set_custom_user_claims(uid, {"independent_claim": {"value": trial}}, app=identity.app)
    token = sign_in(settings, email, password)
    accounts = AccountService(identity, FirebaseAccountReader(identity), database)
    assert accounts.save_registration_draft(token, body()).registration_intent_confirmed
    auth.update_user(uid, email_verified=True, app=identity.app)
    admin = CountingAdmin(identity)
    worker = OnboardingService(
        identity, admin, GateRepository(database), registration_epoch=int(time.time()) - 60
    )
    roles = ["OWNER", "TENANT" if conflicting else "OWNER"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(outcome, lambda role=role: worker.onboard(token, body(role)))
            for role in roles
        ]
        results = [future.result(20) for future in futures]
    statuses = sorted(result[0] for result in results)
    probe_row = (
        database.client.collection("accountOnboarding").document(account_key(uid)).get().to_dict()
        or {}
    )
    probe_lock = (
        database.client.collection("accountClaimLocks").document(account_key(uid)).get().to_dict()
        or {}
    )
    probe_user = auth.get_user(uid, app=identity.app)
    print(
        json.dumps(
            {
                "trial_diagnostic": trial + 1,
                "scenario": "conflicting" if conflicting else "same-role",
                "outcomes": results,
                "writer_calls": admin.calls,
                "transport_outcome": admin.last_write_outcome,
                "row_state": probe_row.get("state"),
                "lock_state": probe_lock.get("state"),
                "failure_phase": probe_row.get("failure_phase"),
                "provider_role": (probe_user.custom_claims or {}).get("eazy_role"),
            }
        )
    )
    if conflicting:
        assert statuses == [200, 409]
    else:
        assert statuses in [
            [200, 200],
            [200, 503],
        ]  # Pending is explicit; never fake successful completion.
    user = auth.get_user(uid, app=identity.app)
    row = database.client.collection("accountOnboarding").document(account_key(uid)).get().to_dict()
    assert admin.calls == 1
    assert row["state"] == "complete" and row["role"] == user.custom_claims["eazy_role"]
    assert user.custom_claims["independent_claim"] == {"value": trial}
    assert worker.onboard(token, body(row["role"])).role.value == row["role"]
    assert admin.calls == 1
    # Sanitized bounded trial evidence; no user identifier, token, email or code.
    print(
        json.dumps(
            {
                "trial": trial + 1,
                "scenario": "conflicting" if conflicting else "same-role",
                "statuses": statuses,
                "auth_writes": admin.calls,
                "state": row["state"],
                "unrelated_claim_retained": True,
                "duplicate_role_assignment": False,
            }
        )
    )


def test_real_existing_user_eligibility_and_lost_completion_reconciliation(runtime):
    settings, identity, database, uids = runtime
    uid, password = uuid4().hex, "Existing-" + uuid4().hex + "7"
    email = uid + "@eazy.test"
    auth.create_user(uid=uid, email=email, password=password, email_verified=True, app=identity.app)
    uids.append(uid)
    token = sign_in(settings, email, password)
    admin = CountingAdmin(identity)
    worker = OnboardingService(
        identity, admin, database, registration_epoch=int(time.time()) + 3600
    )
    assert outcome(lambda: worker.onboard(token, body("TENANT"))) == (
        403,
        "EXISTING_ACCOUNT_REVIEW",
    )
    database.client.collection("accountEligibility").document(account_key(uid)).create(
        {"approved": True}
    )
    original = worker._finish
    worker._finish = lambda *args: (_ for _ in ()).throw(
        AppError("DATABASE_UNAVAILABLE", "Unavailable.", 503)
    )
    assert outcome(lambda: worker.onboard(token, body("TENANT"))) == (503, "ONBOARDING_PENDING")
    row = database.client.collection("accountOnboarding").document(account_key(uid)).get().to_dict()
    assert row["state"] == "uncertain" and admin.calls == 1
    assert outcome(lambda: worker.onboard(token, body("TENANT"))) == (503, "ONBOARDING_PENDING")
    worker._finish = original
    worker.reconcile_quiescent(uid, row["attempt_id"], acknowledgement=ACK)
    assert worker.onboard(token, body("TENANT")).role == Role.TENANT and admin.calls == 1
    auth.set_custom_user_claims(
        uid, {}, app=identity.app
    )  # Controlled emulator-only revocation fixture.
    assert outcome(lambda: worker.onboard(token, body("TENANT"))) == (403, "ROLE_REMOVED")
    assert admin.calls == 1


def test_real_classified_double_503_with_injected_finish_failure(runtime):
    """A known failure path, not retrospective proof of the historical incident."""
    settings, identity, database, uids = runtime
    uid, password = uuid4().hex, "Fault-" + uuid4().hex + "7"
    email = uid + "@eazy.test"
    auth.create_user(
        uid=uid, email=email, password=password, email_verified=False, app=identity.app
    )
    uids.append(uid)
    token = sign_in(settings, email, password)
    accounts = AccountService(identity, FirebaseAccountReader(identity), database)
    assert accounts.save_registration_draft(token, body()).registration_intent_confirmed
    auth.update_user(uid, email_verified=True, app=identity.app)
    entered, release = Event(), Event()

    class HeldAdmin(CountingAdmin):
        def set_claims(self, uid, claims):
            super().set_claims(uid, claims)
            entered.set()
            assert release.wait(10)

    admin = HeldAdmin(identity)
    worker = OnboardingService(identity, admin, database, registration_epoch=int(time.time()) - 60)
    original = worker._finish
    worker._finish = lambda *args: (_ for _ in ()).throw(
        AppError("DATABASE_UNAVAILABLE", "Injected finish failure.", 503)
    )
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(outcome, lambda: worker.onboard(token, body()))
        try:
            assert entered.wait(10)
            second = outcome(lambda: worker.onboard(token, body()))
        finally:
            release.set()
        results = [first.result(15), second]
    key = account_key(uid)
    row = database.client.collection("accountOnboarding").document(key).get().to_dict()
    lock = database.client.collection("accountClaimLocks").document(key).get().to_dict()
    claims = auth.get_user(uid, app=identity.app).custom_claims
    snapshot = {
        "cause": "explicitly_injected_finish_failure",
        "outcomes": results,
        "onboarding": row,
        "lock": lock,
        "auth_claims": claims,
        "writer_calls": admin.calls,
    }
    folder = os.environ.get("EAZY_ACCOUNT_EVIDENCE_DIR")
    if folder:
        target = Path(folder) / "classified-injected-double-503-before-reconciliation.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(snapshot, indent=2) + "\n")
    assert sorted(status for status, _ in results) == [503, 503]
    assert row["state"] == "uncertain" and row["failure_phase"] == "finish"
    assert lock["state"] == "held" and claims["eazy_role"] == "OWNER" and admin.calls == 1
    worker._finish = original
    worker.reconcile_quiescent(uid, row["attempt_id"], acknowledgement=ACK)
    assert worker.onboard(token, body()).role == Role.OWNER and admin.calls == 1


def test_real_loopback_api_private_worker_and_auth_rest_composition(runtime, monkeypatch):
    import secrets
    import socket
    import threading
    from contextlib import contextmanager

    import uvicorn

    from eazy.accounts.emulator import create_local_api, create_local_worker

    settings, identity, database, uids = runtime
    local_secret = secrets.token_urlsafe(32)
    monkeypatch.setenv("EAZY_ENV", "test")
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "demo-eazy-local")
    monkeypatch.setenv("EAZY_FINANCIAL_SIMULATION", "false")
    monkeypatch.setenv("EAZY_ONBOARDING_LOCAL_CALLER_TOKEN", local_secret)
    monkeypatch.setenv("EAZY_ONBOARDING_REGISTRATION_EPOCH", str(int(time.time()) - 60))
    uid, password = uuid4().hex, "Private-" + uuid4().hex + "7"
    email = uid + "@eazy.test"
    auth.create_user(
        uid=uid, email=email, password=password, email_verified=False, app=identity.app
    )
    uids.append(uid)
    token = sign_in(settings, email, password)

    @contextmanager
    def server(factory):
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        if factory is create_local_worker:
            monkeypatch.setenv("EAZY_ONBOARDING_LOCAL_WORKER_URL", f"http://127.0.0.1:{port}")
        app = uvicorn.Server(
            uvicorn.Config(
                factory,
                factory=True,
                host="127.0.0.1",
                port=port,
                access_log=False,
                log_config=None,
                proxy_headers=False,
            )
        )
        thread = threading.Thread(target=lambda: app.run(sockets=[sock]), daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 8
            while not app.started:
                assert thread.is_alive() and time.monotonic() < deadline
                time.sleep(0.02)
            yield f"http://127.0.0.1:{port}"
        finally:
            app.should_exit = True
            thread.join(8)
            sock.close()
            assert not thread.is_alive()

    with server(create_local_worker) as private, server(create_local_api) as public:
        headers = {"Authorization": "Bearer " + token}
        with httpx.Client(timeout=15) as client:
            assert (
                client.post(
                    private + "/internal/onboarding", headers=headers, json=body().model_dump()
                ).status_code
                == 403
            )
            for denied_role in ["OWNER", "TENANT"]:
                denied_uid = uuid4().hex
                denied_password = "Denied-" + uuid4().hex + "9"
                denied_email = denied_uid + "@eazy.test"
                auth.create_user(
                    uid=denied_uid,
                    email=denied_email,
                    password=denied_password,
                    email_verified=True,
                    app=identity.app,
                )
                uids.append(denied_uid)
                denied_token = sign_in(settings, denied_email, denied_password)
                denied_headers = {"Authorization": "Bearer " + denied_token}
                for path in ["/account/registration-draft", "/account/onboarding"]:
                    denied = client.post(
                        public + "/api/v1" + path,
                        headers=denied_headers,
                        json=body(denied_role).model_dump(),
                    )
                    assert denied.status_code == 409
                    assert denied.json()["error"]["code"] == "REGISTRATION_INTENT_REQUIRED"
                    assert denied.json()["error"]["retryable"] is False
                direct = client.post(
                    private + "/internal/onboarding",
                    json=body(denied_role).model_dump(),
                    headers={
                        "Authorization": "Bearer " + local_secret,
                        "X-EaZy-Caller-Token": local_secret,
                        "X-EaZy-User-Token": denied_token,
                    },
                )
                assert direct.status_code == 409
                assert not auth.get_user(denied_uid, app=identity.app).custom_claims
                for collection in [
                    "accountRegistrationDrafts",
                    "accountProfiles",
                    "accountOnboarding",
                    "accountClaimLocks",
                ]:
                    assert (
                        not database.client.collection(collection)
                        .document(account_key(denied_uid))
                        .get()
                        .exists
                    )
            response = client.get(public + "/api/v1/account", headers=headers)
            assert response.status_code == 200 and response.json()["role"] is None
            assert response.json()["onboarding_available"] is True
            intent = client.post(
                public + "/api/v1/account/registration-draft",
                headers=headers,
                json=body().model_dump(),
            )
            assert intent.status_code == 200 and intent.json()["reserved_role"] == "OWNER"
            assert intent.json()["role"] is None
            assert intent.json()["registration_intent_confirmed"] is True
            auth.update_user(uid, email_verified=True, app=identity.app)
            created = client.post(
                public + "/api/v1/account/onboarding", headers=headers, json=body().model_dump()
            )
            assert created.status_code == 200 and created.json()["role"] == "OWNER"
            assert client.get(public + "/api/v1/me", headers=headers).json() == {
                "uid": uid,
                "role": "OWNER",
            }
            assert (
                client.get(public + "/api/v1/wallets/personal", headers=headers).status_code == 403
            )
            assert (
                client.post(
                    public + "/api/v1/device-ingestion", headers=headers, json={}
                ).status_code
                == 404
            )
            assert (
                client.patch(
                    public + "/api/v1/account/profile",
                    headers=headers,
                    json={"username": "safe_profile", "revision": 1, "role": "TENANT"},
                ).status_code
                == 422
            )
    stored = (
        database.client.collection("accountOnboarding").document(account_key(uid)).get().to_dict()
    )
    assert stored["state"] == "complete" and stored["role"] == "OWNER"
