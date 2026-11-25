"""Real emulator checks: never considered passed when emulator startup is blocked."""

import uuid
from dataclasses import dataclass, field

import httpx
import pytest
from fastapi.testclient import TestClient
from firebase_admin import auth

from eazy.config import Settings
from eazy.firebase_identity import FirebaseIdentityAdapter
from eazy.main import create_app

pytestmark = pytest.mark.emulator


@dataclass
class LocalIdentity:
    config: Settings
    adapter: FirebaseIdentityAdapter = field(repr=False)
    uid: str
    token: str = field(repr=False)


@pytest.fixture
def local_identity():
    config = Settings(_env_file=None, EAZY_ENV="test")
    adapter = FirebaseIdentityAdapter(config)
    uid = "integration-" + uuid.uuid4().hex
    password = uuid.uuid4().hex
    try:
        auth.create_user(
            uid=uid,
            email=uid + "@eazy.test",
            password=password,
            email_verified=True,
            app=adapter.app,
        )
        auth.set_custom_user_claims(uid, {"eazy_role": "TENANT"}, app=adapter.app)
        signed_in = httpx.post(
            f"http://{config.auth_host}/identitytoolkit.googleapis.com/v1/accounts:signInWithPassword",
            params={"key": "demo-api-key"},
            json={"email": uid + "@eazy.test", "password": password, "returnSecureToken": True},
            timeout=10,
        )
        assert signed_in.status_code == 200
        token = signed_in.json()["idToken"]
        yield LocalIdentity(config, adapter, uid, token)
    finally:
        auth.delete_user(uid, app=adapter.app)
        adapter.close()


@pytest.mark.auth_emulator
def test_auth_verification_current_role_and_disabled_account(local_identity):
    config, adapter = local_identity.config, local_identity.adapter
    uid, token = local_identity.uid, local_identity.token
    verified = adapter.verify(token)
    assert verified.uid == uid
    assert type(verified.auth_time) is int
    headers = {"Authorization": "Bearer " + token}
    with TestClient(create_app(config)) as client:
        assert client.get("/api/v1/me", headers=headers).json() == {"uid": uid, "role": "TENANT"}
        # Current role is read from Auth, not trusted from old token claims.
        auth.set_custom_user_claims(uid, {"eazy_role": "BOTH"}, app=adapter.app)
        assert client.get("/api/v1/me", headers=headers).status_code == 403
        auth.update_user(uid, disabled=True, app=adapter.app)
        assert client.get("/api/v1/me", headers=headers).status_code == 401


@pytest.mark.data_emulator
def test_firestore_and_rtdb_deny_unauthenticated_and_authenticated_clients(local_identity):
    config, adapter = local_identity.config, local_identity.adapter
    uid, token = local_identity.uid, local_identity.token
    assert adapter.verify(token).uid == uid  # A genuinely authenticated local identity.
    for identity_headers in ({}, {"Authorization": "Bearer " + token}):
        firestore = (
            f"http://{config.firestore_host}/v1/projects/{config.project_id}"
            "/databases/(default)/documents/foundation-check/item"
        )
        for response in (
            httpx.get(firestore, headers=identity_headers, timeout=10),
            httpx.patch(firestore, headers=identity_headers, json={}, timeout=10),
        ):
            assert response.status_code == 403
            assert response.json()["error"]["status"] == "PERMISSION_DENIED"
        database = f"http://{config.database_host}/foundation-check.json"
        # RTDB REST uses a query token; never print the requested URL.
        params = {"ns": config.project_id}
        if identity_headers:
            params["auth"] = token
        for response in (
            httpx.get(database, params=params, timeout=10),
            httpx.put(database, params=params, json={}, timeout=10),
        ):
            assert response.status_code in {401, 403}
            assert response.json()["error"].strip().lower() == "permission denied"
