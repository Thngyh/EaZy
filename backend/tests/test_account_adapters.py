"""No ambient cloud calls: private invocation, fail-closed startup and account API contracts."""

import os
import subprocess
import sys
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from cloud_support import clean_cloud_environment, staging
from fastapi.testclient import TestClient
from management_support import MemoryRepository
from telemetry_support import MemoryProjection
from test_accounts import Admin, body, expect_error

from eazy.accounts.models import AccountResponse
from eazy.accounts.proxy import PrivateOnboardingProxy, worker_url
from eazy.accounts.service import AccountService
from eazy.accounts.worker import GoogleCallerVerifier
from eazy.accounts.worker_runtime import worker_configuration
from eazy.config import Settings
from eazy.domain import AppError
from eazy.main import create_app


@pytest.mark.parametrize(
    "url",
    [
        "http://worker.a.run.app",
        "https://worker.a.run.app/",
        "https://worker.a.run.app/path",
        "https://worker.a.run.app?secret=1",
        "https://user@worker.a.run.app",
        "https://worker.a.run.app#fragment",
        "https://worker.a.run.app:443",
        "https://worker.a.run.app\n",
        "https://worker.a.run.app\u2003",
        "https://metadata.google.internal",
        "https://worker.a.run.app.example.test",
        "https://127.0.0.1",
        "https://worker.a.run.app\\bad",
        "https://.run.app",
        "https://bad%0a.run.app",
    ],
)
def test_private_worker_destination_rejects_noncanonical_or_untrusted_urls(url):
    with pytest.raises(ValueError):
        worker_url(url)


def test_ordinary_api_import_does_not_compose_privileged_writer():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import eazy.main; "
            "assert 'eazy.accounts.firebase_writer' not in sys.modules; "
            "assert 'eazy.accounts.worker_runtime' not in sys.modules",
        ],
        env=os.environ.copy(),
        capture_output=True,
    )
    assert result.returncode == 0


def test_google_caller_verifies_crypto_audience_then_exact_service_account(monkeypatch):
    value = {"email": "api@eazy-staging-4aca4.iam.gserviceaccount.com", "email_verified": True}
    verify = Mock(return_value=value)
    monkeypatch.setattr("eazy.accounts.worker.id_token.verify_oauth2_token", verify)
    caller = GoogleCallerVerifier("https://worker.a.run.app", value["email"])
    caller.verify("synthetic-google-id-token")
    assert verify.call_args.args[0] == "synthetic-google-id-token"
    assert verify.call_args.args[2] == "https://worker.a.run.app"
    verify.side_effect = ValueError("private credentials must not escape")
    expect_error("CALLER_DENIED", lambda: caller.verify("expired"), 403)


@pytest.mark.parametrize("project", ["eazy-1d9af", "unexpected-project", "demo-eazy-local"])
def test_worker_rejects_wrong_project_before_adc_or_any_sdk(monkeypatch, project):
    monkeypatch.setenv("EAZY_ENV", "staging")
    monkeypatch.setenv("FIREBASE_PROJECT_ID", project)
    runtime = Mock(side_effect=AssertionError("No ambient credentials"))
    monkeypatch.setattr("eazy.accounts.worker_runtime.CloudRuntime", runtime)
    with pytest.raises(ValueError):
        worker_configuration()
    runtime.assert_not_called()


def test_production_project_is_rejected_by_settings_before_cloud_initialization():
    with pytest.raises(ValueError):
        Settings(_env_file=None, FIREBASE_PROJECT_ID="eazy-1d9af")


def test_default_worker_is_disabled_even_for_approved_project(monkeypatch):
    monkeypatch.setenv("EAZY_ENV", "staging")
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "eazy-staging-4aca4")
    monkeypatch.delenv("EAZY_ONBOARDING_ENABLED", raising=False)
    with pytest.raises(ValueError):
        worker_configuration()


def proxy_fixture(monkeypatch, status=200, payload=None):
    settings = SimpleNamespace(
        project_id="eazy-staging-4aca4",
        runtime_service_account="api@eazy-staging-4aca4.iam.gserviceaccount.com",
    )
    runtime = SimpleNamespace(settings=settings, request=Mock(), assert_configuration=Mock())
    credential = Mock(
        token="synthetic-private-caller-token",
        service_account_email=settings.runtime_service_account,
    )
    constructor = Mock(return_value=credential)
    monkeypatch.setattr("eazy.accounts.proxy.IDTokenCredentials", constructor)
    response = Mock(status_code=status)
    response.json.return_value = payload or AccountResponse(
        uid="new-a",
        email="new-a@eazy.test",
        email_verified=True,
        role="OWNER",
        onboarding_state="ready",
        onboarding_available=True,
    ).model_dump(mode="json")
    session = Mock()
    session.post.return_value = response
    manager = Mock()
    manager.__enter__ = Mock(return_value=session)
    manager.__exit__ = Mock(return_value=False)
    monkeypatch.setattr("eazy.accounts.proxy.requests.Session", Mock(return_value=manager))
    return (
        PrivateOnboardingProxy(runtime, "https://worker.a.run.app"),
        session,
        credential,
        constructor,
    )


def test_proxy_uses_two_distinct_tokens_fixed_audience_and_no_redirects(monkeypatch):
    proxy, session, credential, constructor = proxy_fixture(monkeypatch)
    result = proxy.submit("synthetic-user-firebase-token", body())
    assert result.uid == "new-a"
    args = session.post.call_args
    assert args.args[0] == "https://worker.a.run.app/internal/onboarding"
    assert args.kwargs["headers"] == {
        "Authorization": "Bearer synthetic-private-caller-token",
        "X-EaZy-Caller-Token": "synthetic-private-caller-token",
        "X-EaZy-User-Token": "synthetic-user-firebase-token",
    }
    assert args.kwargs["allow_redirects"] is False and args.kwargs["timeout"] == (2, 8)
    assert constructor.call_args.kwargs["target_audience"] == "https://worker.a.run.app"
    assert "password" not in args.kwargs["json"]
    credential.refresh.assert_called_once()


@pytest.mark.parametrize("status", [302, 307, 500])
def test_proxy_does_not_follow_redirect_or_expose_remote_failure(monkeypatch, status):
    proxy, session, _, _ = proxy_fixture(monkeypatch, status)
    expect_error("ONBOARDING_UNAVAILABLE", lambda: proxy.submit("user-token", body()), 503)
    assert session.post.call_count == 1


def test_proxy_and_account_service_reject_response_for_other_uid(monkeypatch):
    response = AccountResponse(
        uid="victim", email=None, email_verified=True, role="OWNER", onboarding_state="ready"
    )
    proxy, _, _, _ = proxy_fixture(monkeypatch, payload=response.model_dump(mode="json"))
    admin = Admin()
    service = AccountService(admin, admin, MemoryRepository(), proxy)
    expect_error("ONBOARDING_UNAVAILABLE", lambda: service.onboard("new-a", body()), 503)


def test_account_staging_headers_and_unassigned_business_access_are_preserved(monkeypatch):
    clean_cloud_environment(monkeypatch)
    admin, repository = Admin(), MemoryRepository()
    service = AccountService(admin, admin, repository)
    app = create_app(
        staging(),
        verifier=admin,
        identities=admin,
        management_repository=repository,
        telemetry_projection=MemoryProjection(),
        account_service=service,
    )
    with TestClient(app) as client:
        headers = {"Authorization": "Bearer new-a", "Origin": "https://staging.example.test"}
        for path, expected in [("/api/v1/account", 200), ("/api/v1/me", 403), ("/docs", 404)]:
            result = client.get(path, headers=headers)
            assert result.status_code == expected
            assert result.headers["cache-control"] == "private, no-store"
            assert result.headers["x-content-type-options"] == "nosniff"
        admin.users["new-a"] = replace(admin.users["new-a"], email_verified=False)
        result = client.patch(
            "/api/v1/account/profile",
            headers=headers,
            json={"username": "profile_name", "revision": 0},
        )
        assert result.status_code == 403 and result.json()["error"]["code"] == "EMAIL_NOT_VERIFIED"
        assert result.headers["cache-control"] == "private, no-store"
    assert not admin.writes


@pytest.mark.parametrize("expires", [None, 0, 1, True, "9999999999"])
def test_account_expiry_check_is_after_sdk_identity_verification(monkeypatch, expires):
    import base64
    import json

    from eazy.accounts.firebase_reader import FirebaseAccountTokenVerifier
    from eazy.domain import VerifiedIdentity
    from eazy.firebase_identity import FirebaseIdentity

    identity = Mock(spec=FirebaseIdentity)
    identity.verify.return_value = VerifiedIdentity("sdk-verified-uid")
    encoded = (
        base64.urlsafe_b64encode(json.dumps({"exp": expires, "sub": "not-an-authority"}).encode())
        .decode()
        .rstrip("=")
    )
    token = "header." + encoded + ".signature"
    verifier = FirebaseAccountTokenVerifier(identity)
    expect_error("INVALID_IDENTITY", lambda: verifier.verify(token), 401)
    identity.verify.assert_called_once_with(token)


def test_account_expiry_wrapper_keeps_verified_uid_and_never_falls_back_on_failed_sdk():
    import base64
    import json
    import time

    from eazy.accounts.firebase_reader import FirebaseAccountTokenVerifier
    from eazy.domain import AppError, VerifiedIdentity
    from eazy.firebase_identity import FirebaseIdentity

    identity = Mock(spec=FirebaseIdentity)
    identity.verify.return_value = VerifiedIdentity("verified-user")
    payload = (
        base64.urlsafe_b64encode(
            json.dumps({"exp": int(time.time()) + 3600, "sub": "untrusted-input"}).encode()
        )
        .decode()
        .rstrip("=")
    )
    token = "header." + payload + ".signature"
    verifier = FirebaseAccountTokenVerifier(identity)
    assert verifier.verify(token).uid == "verified-user"
    identity.verify.side_effect = AppError("INVALID_IDENTITY", "Invalid.", 401)
    expect_error("INVALID_IDENTITY", lambda: verifier.verify(token), 401)


@pytest.mark.parametrize("failure", [False, True])
def test_claims_transport_uses_one_post_without_hidden_sdk_or_http_retries(monkeypatch, failure):
    import json

    import requests

    from eazy.accounts.firebase_writer import FirebaseClaimsAdmin
    from eazy.firebase_identity import FirebaseIdentityAdapter

    identity = Mock(spec=FirebaseIdentityAdapter)
    identity.app = SimpleNamespace(project_id="demo-eazy-local")
    identity.auth_host = "127.0.0.1:9099"
    session = Mock()
    response = Mock(status_code=200)
    response.json.return_value = {"localId": "new-a"}
    session.post.side_effect = (
        requests.exceptions.ReadTimeout("raw private details") if failure else None
    )
    session.post.return_value = response
    manager = Mock()
    manager.__enter__ = Mock(return_value=session)
    manager.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(
        "eazy.accounts.firebase_writer.requests.Session", Mock(return_value=manager)
    )
    writer = FirebaseClaimsAdmin(identity)
    claims = {"unrelated": {"preserved": 1}, "eazy_role": "OWNER"}
    if failure:
        expect_error("CLAIM_OUTCOME_UNKNOWN", lambda: writer.set_claims("new-a", claims), 503)
    else:
        writer.set_claims("new-a", claims)
    assert session.post.call_count == 1
    assert session.post.call_args.kwargs["allow_redirects"] is False
    assert session.post.call_args.kwargs["timeout"] == (2, 5)
    assert json.loads(session.post.call_args.kwargs["json"]["customAttributes"]) == claims
    assert len(session.mount.call_args_list) == 2
    assert all(call.args[1].max_retries.total == 0 for call in session.mount.call_args_list)


def test_real_google_metadata_credential_constructor_is_compatible_without_network(monkeypatch):
    from google.auth.compute_engine import IDTokenCredentials

    info = Mock(
        return_value={"email": "api@eazy-staging-4aca4.iam.gserviceaccount.com", "scopes": []}
    )
    monkeypatch.setattr(
        "google.auth.compute_engine.credentials._metadata.get_service_account_info", info
    )

    def refresh(credential, request):
        credential.token = "synthetic-metadata-token"

    monkeypatch.setattr(IDTokenCredentials, "refresh", refresh)
    proxy, session, _, _ = proxy_fixture(monkeypatch)
    # Use the genuine constructor; the previous mock-only test could hide forbidden kwargs.
    monkeypatch.setattr("eazy.accounts.proxy.IDTokenCredentials", IDTokenCredentials)
    assert proxy.submit("synthetic-user-token", body()).uid == "new-a"
    assert (
        session.post.call_args.kwargs["headers"]["Authorization"]
        == "Bearer synthetic-metadata-token"
    )
    info.assert_called_once()


def test_proxy_preserves_nonretryable_missing_intent_409(monkeypatch):
    proxy, session, _, _ = proxy_fixture(
        monkeypatch, 409, {"error": {"code": "REGISTRATION_INTENT_REQUIRED", "retryable": False}}
    )
    with pytest.raises(AppError) as failure:
        proxy.submit("synthetic-user-token", body())
    assert failure.value.code == "REGISTRATION_INTENT_REQUIRED"
    assert failure.value.status == 409 and failure.value.retryable is False
    assert session.post.call_count == 1
