import base64
import io
import json
import logging
import time

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from eazy.config import Settings
from eazy.domain import AppError, Principal, Resource, Role
from eazy.firebase_identity import FirebaseIdentityAdapter
from eazy.logging import JsonFormatter
from eazy.main import create_app
from eazy.repositories import DenyAllScopeRepository
from eazy.services import AuthorizationService


class FixtureIdentity:
    def verify(self, token: str) -> str:
        if token != "fixture-only-test-token":
            raise AppError("INVALID_IDENTITY", "Firebase identity is invalid or expired.", 401)
        return "fixture-user"

    def current_role(self, uid: str) -> Role | None:
        return Role.TENANT


@pytest.fixture
def client():
    config = Settings(_env_file=None, EAZY_ENV="test")
    identity = FixtureIdentity()
    with TestClient(create_app(config, verifier=identity, identities=identity)) as test_client:
        yield test_client


def test_health_is_versioned_liveness_not_readiness(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "environment": "test",
        "firebase_mode": "emulators",
        "project_id": "demo-eazy-local",
    }
    assert response.headers["X-Request-ID"]
    assert client.get("/health").status_code == 404


@pytest.mark.parametrize("header", [None, "Basic abc", "Bearer invalid-token", "Bearer"])
def test_identity_rejected_without_valid_verification(client, header):
    headers = {"Authorization": header} if header else {}
    response = client.get("/api/v1/me", headers=headers)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json()["error"]["request_id"] == response.headers["X-Request-ID"]
    assert "invalid-token" not in response.text


def test_role_is_server_controlled_and_request_extra_fields_rejected(client):
    headers = {"Authorization": "Bearer fixture-only-test-token"}
    response = client.post("/api/v1/auth/verify", headers=headers, json={"platform": "OWNER_WEB"})
    assert response.json() == {"uid": "fixture-user", "role": "TENANT"}
    for body in ({"platform": "BOTH"}, {"platform": "OWNER_WEB", "role": "OWNER"}):
        rejected = client.post("/api/v1/auth/verify", headers=headers, json=body)
        assert rejected.status_code == 422
        assert "input" not in rejected.json()["error"]["details"]


def test_unprovisioned_account_fails_closed():
    class Unassigned(FixtureIdentity):
        def current_role(self, uid):
            return None

    identity = Unassigned()
    with TestClient(
        create_app(Settings(_env_file=None), verifier=identity, identities=identity)
    ) as c:
        response = c.get("/api/v1/me", headers={"Authorization": "Bearer fixture-only-test-token"})
        assert response.status_code == 403


@pytest.mark.parametrize(
    "values",
    [
        {"EAZY_ENV": "production"},
        {"EAZY_ENV": "staging"},
        {"EAZY_USE_EMULATORS": False},
        {"FIREBASE_PROJECT_ID": "real-cloud-project"},
        {"FIREBASE_AUTH_EMULATOR_HOST": "identitytoolkit.googleapis.com:443"},
        {"FIRESTORE_EMULATOR_HOST": "10.0.0.1:8081"},
        {"FIREBASE_DATABASE_EMULATOR_HOST": "https://localhost:9000"},
        {"FIREBASE_AUTH_EMULATOR_HOST": "user@localhost:9099"},
        {"EAZY_WEB_ORIGINS": "https://example.com"},
    ],
)
def test_settings_reject_cloud_or_unsafe_hosts(values):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **values)


def test_scope_checks_are_deny_default_and_not_cached():
    principal = Principal("tenant", Role.TENANT)
    resource = Resource("monitoring_point", "point-a")
    with pytest.raises(AppError):
        AuthorizationService(DenyAllScopeRepository()).require_access(principal, resource)

    class MutableMembership:
        active = True

        def has_current_access(self, who, target):
            return self.active and who == principal and target == resource

    membership = MutableMembership()
    service = AuthorizationService(membership)
    service.require_access(principal, resource)
    membership.active = False
    with pytest.raises(AppError):
        service.require_access(principal, resource)


def test_logging_and_validation_do_not_expose_secrets(client):
    output = io.StringIO()
    handler = logging.StreamHandler(output)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("eazy")
    logger.addHandler(handler)
    try:
        response = client.post(
            "/api/v1/auth/verify?token=never-log-query-secret",
            headers={"Authorization": "Bearer fixture-only-test-token"},
            json={"platform": "never-log-body-secret"},
        )
        assert response.status_code == 422
        assert "never-log" not in output.getvalue() + response.text
        assert "fixture-only-test-token" not in output.getvalue()
    finally:
        logger.removeHandler(handler)


def test_real_firebase_sdk_rejects_malformed_token_without_network():
    adapter = FirebaseIdentityAdapter(Settings(_env_file=None))
    try:
        with pytest.raises(AppError) as error:
            adapter.verify("malformed-non-jwt")
        assert error.value.status == 401
    finally:
        adapter.close()


def test_internal_failure_has_sanitized_response(client):
    @client.app.get("/test-failure")
    def fail():
        raise RuntimeError("never-log-exception-secret")

    response = client.get("/test-failure")
    assert response.status_code == 500
    assert "never-log" not in response.text


def test_cors_restricts_to_explicit_local_origin(client):
    headers = {"Origin": "https://example.com", "Access-Control-Request-Method": "POST"}
    assert client.options("/api/v1/auth/verify", headers=headers).status_code == 400
    headers["Origin"] = "http://localhost:8080"
    assert client.options("/api/v1/auth/verify", headers=headers).status_code == 200


def test_emulator_config_cannot_be_removed_after_adapter_creation(monkeypatch):
    adapter = FirebaseIdentityAdapter(Settings(_env_file=None))
    try:
        monkeypatch.delenv("FIREBASE_AUTH_EMULATOR_HOST")
        with pytest.raises(AppError) as error:
            adapter.verify("any-value")
        assert error.value.code == "EMULATOR_CONFIGURATION_CHANGED"
    finally:
        adapter.close()


def test_example_is_a_valid_backend_configuration():
    from eazy.config import ROOT

    assert Settings(_env_file=ROOT / ".env.example").project_id == "demo-eazy-local"


def test_startup_settings_errors_do_not_echo_supplied_values(monkeypatch):
    from eazy.config import load_settings

    monkeypatch.setenv("FIREBASE_AUTH_EMULATOR_HOST", "never-log-settings-secret:9099")
    with pytest.raises(RuntimeError) as error:
        load_settings()
    assert "never-log" not in str(error.value)


def test_firebase_sdk_rejects_tokens_from_another_project_before_user_lookup():
    def encoded(value):
        return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")

    claims = {
        "aud": "another-project",
        "iss": "https://securetoken.google.com/another-project",
        "sub": "fixture",
        "iat": int(time.time()),
        "exp": int(time.time()) + 3600,
    }
    token = encoded({"alg": "none", "typ": "JWT"}) + "." + encoded(claims) + "."
    adapter = FirebaseIdentityAdapter(Settings(_env_file=None))
    try:
        with pytest.raises(AppError) as error:
            adapter.verify(token)
        assert error.value.status == 401
    finally:
        adapter.close()


def test_rtdb_rules_target_the_namespace_used_by_local_clients():
    from eazy.config import ROOT

    configuration = json.loads((ROOT / "firebase/firebase.json").read_text())
    # Object-form config silently selects project-default-rtdb in Firebase CLI.
    # The app and REST tests deliberately use the demo project ID as namespace.
    assert isinstance(configuration["database"], list)
    assert len(configuration["database"]) == 1
    database = configuration["database"][0]
    assert database["instance"] == Settings(_env_file=None).project_id
    rules = json.loads((ROOT / "firebase" / database["rules"]).read_text())
    assert rules["rules"][".read"] is False
    assert rules["rules"][".write"] is False
