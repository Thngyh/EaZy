"""Configuration rejection matrix; no cloud SDK or resource access."""

import os
from unittest.mock import Mock

import pytest
from cloud_support import (
    ACCOUNT,
    DATABASE,
    PROJECT,
    clean_cloud_environment,
    staging,
    staging_values,
)
from fastapi.testclient import TestClient
from management_support import FixtureIdentity, MemoryRepository
from pydantic import ValidationError
from telemetry_support import MemoryProjection

from eazy.config import Settings, load_settings
from eazy.firebase_identity import FirebaseIdentityAdapter
from eazy.main import create_app
from eazy.management.firestore import FirestoreManagementRepository
from eazy.telemetry.rtdb import RtdbProjection


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    clean_cloud_environment(monkeypatch)


def test_profiles_are_explicit_and_local_defaults_are_compatible():
    local = Settings(_env_file=None)
    assert local.local_hosts == ("127.0.0.1:9099", "127.0.0.1:8081", "127.0.0.1:9000")
    cloud = staging()
    assert cloud.project_id == cloud.database_project_id == cloud.staging_project_id == PROJECT
    assert cloud.runtime_service_account == ACCOUNT and cloud.database_url == DATABASE
    assert cloud.auth_host is cloud.firestore_host is cloud.database_host is None
    with pytest.raises(ValueError):
        _ = cloud.local_hosts


@pytest.mark.parametrize(
    "origin",
    [
        "https://staging.example.test?",
        "https://staging.example.test#",
        "https://staging.example.test:",
    ],
)
def test_staging_empty_origin_components_fail_before_adapter_initialization(monkeypatch, origin):
    constructor = Mock(side_effect=AssertionError("Invalid origins must not initialize adapters"))
    for name in (
        "CloudRuntime",
        "CloudIdentityAdapter",
        "CloudFirestoreRepository",
        "CloudRtdbProjection",
        "FirebaseIdentityAdapter",
        "FirestoreManagementRepository",
        "RtdbProjection",
    ):
        monkeypatch.setattr("eazy.main." + name, constructor)
    for name, value in staging_values(EAZY_WEB_ORIGINS=origin).items():
        monkeypatch.setenv(name, str(value))
    with pytest.raises(RuntimeError, match="Invalid settings"):
        create_app()
    constructor.assert_not_called()
    with pytest.raises(ValidationError):
        staging(EAZY_WEB_ORIGINS=origin)


@pytest.mark.parametrize("codepoint", [*range(32), 127], ids=lambda code: f"U+{code:04X}")
def test_staging_rejects_all_ascii_origin_controls(codepoint):
    origin = "https://staging.exa" + chr(codepoint) + "mple.test"
    with pytest.raises(ValidationError):
        staging(EAZY_WEB_ORIGINS=origin)


@pytest.mark.parametrize("control", ["\t", "\r", "\n"], ids=["TAB", "CR", "LF"])
@pytest.mark.parametrize(
    "template",
    [
        "{}https://staging.example.test",
        "https://staging.example.test{}",
        "ht{}tps://staging.example.test",
        "https:{}//staging.example.test",
        "https://{}staging.example.test",
        "https://staging.exa{}mple.test",
        "https://staging.example.test:{}8443",
        "https://staging.example.test:8443{}",
        "https://staging.example.test{}, https://review.example.test",
        "https://staging.example.test,{}https://review.example.test",
    ],
    ids=[
        "leading",
        "trailing",
        "scheme",
        "after-scheme",
        "before-host",
        "host",
        "before-port",
        "after-port",
        "before-comma",
        "after-comma",
    ],
)
def test_staging_raw_origin_controls_fail_before_adapter_initialization(
    monkeypatch, control, template
):
    origin = template.format(control)
    constructor = Mock(side_effect=AssertionError("Invalid origins must not initialize adapters"))
    for name in (
        "CloudRuntime",
        "CloudIdentityAdapter",
        "CloudFirestoreRepository",
        "CloudRtdbProjection",
        "FirebaseIdentityAdapter",
        "FirestoreManagementRepository",
        "RtdbProjection",
    ):
        monkeypatch.setattr("eazy.main." + name, constructor)
    with pytest.raises(ValidationError):
        staging(EAZY_WEB_ORIGINS=origin)
    for name, value in staging_values(EAZY_WEB_ORIGINS=origin).items():
        monkeypatch.setenv(name, str(value))
    with pytest.raises(RuntimeError, match="Invalid settings"):
        load_settings()
    with pytest.raises(RuntimeError, match="Invalid settings"):
        create_app()
    constructor.assert_not_called()


@pytest.mark.parametrize(
    "profile,raw_origins,expected",
    [
        ("staging", "https://staging.example.test", ["https://staging.example.test"]),
        (
            "staging",
            "https://staging.example.test,https://review.example.test",
            ["https://staging.example.test", "https://review.example.test"],
        ),
        (
            "staging",
            " https://staging.example.test , https://review.example.test:8443 ",
            ["https://staging.example.test", "https://review.example.test:8443"],
        ),
        ("test", "http://localhost:8080", ["http://localhost:8080"]),
        (
            "test",
            " http://127.0.0.1:8080 , http://[::1]:8080 ",
            ["http://127.0.0.1:8080", "http://[::1]:8080"],
        ),
    ],
)
def test_valid_origin_lists_preserve_exact_preflight_allowlist(profile, raw_origins, expected):
    config = (
        staging(EAZY_WEB_ORIGINS=raw_origins)
        if profile == "staging"
        else Settings(_env_file=None, EAZY_ENV=profile, EAZY_WEB_ORIGINS=raw_origins)
    )
    assert config.web_origins == raw_origins
    assert config.origins == expected
    identity = FixtureIdentity()
    with TestClient(
        create_app(
            config,
            verifier=identity,
            identities=identity,
            management_repository=MemoryRepository(),
            telemetry_projection=MemoryProjection(),
        )
    ) as client:
        for origin in expected:
            response = client.options(
                "/api/v1/auth/verify",
                headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
            )
            assert response.status_code == 200
            assert response.headers["access-control-allow-origin"] == origin
        rejected = client.options(
            "/api/v1/auth/verify",
            headers={
                "Origin": "https://unlisted.example.test",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert rejected.status_code == 400
        assert "access-control-allow-origin" not in rejected.headers


@pytest.mark.parametrize(
    "change",
    [
        {"EAZY_ENV": "production"},
        {"EAZY_USE_EMULATORS": True},
        {"FIREBASE_PROJECT_ID": "demo-eazy-local"},
        {"FIREBASE_PROJECT_ID": "Other Project"},
        {"FIREBASE_PROJECT_ID": "different-project"},
        {"EAZY_STAGING_PROJECT_ID": "different-project"},
        {"EAZY_RTDB_PROJECT_ID": "different-project"},
        {"EAZY_RTDB_PROJECT_ID": None},
        {"EAZY_STAGING_PROJECT_ID": None},
        {"EAZY_RUNTIME_SERVICE_ACCOUNT": None},
        {"EAZY_RUNTIME_SERVICE_ACCOUNT": "default"},
        {"EAZY_RUNTIME_SERVICE_ACCOUNT": "eazy-api@other-project.iam.gserviceaccount.com"},
        {"EAZY_FINANCIAL_SIMULATION": True},
        {"EAZY_TEST_VERIFIER_UIDS": "operator"},
        {"EAZY_DEVICE_TELEMETRY_ENABLED": True},
        {"FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099"},
        {"FIRESTORE_EMULATOR_HOST": "127.0.0.1:8081"},
        {"FIREBASE_DATABASE_EMULATOR_HOST": "127.0.0.1:9000"},
        {"EAZY_RTDB_URL": None},
        {"EAZY_RTDB_URL": "http://example.firebaseio.com"},
        {"EAZY_RTDB_URL": "https://localhost:9000"},
        {"EAZY_RTDB_URL": "https://example.firebaseio.com.attacker.test"},
        {"EAZY_RTDB_URL": "https://user@example.firebaseio.com"},
        {"EAZY_RTDB_URL": "https://-invalid.firebaseio.com"},
        {"EAZY_WEB_ORIGINS": "https://invalid-.example.test"},
        {"EAZY_RTDB_URL": DATABASE + "/live"},
        {"EAZY_RTDB_URL": DATABASE + "?ns=another"},
        {"EAZY_RTDB_URL": DATABASE + "#fragment"},
        {"EAZY_RTDB_URL": DATABASE + ":443"},
        {"EAZY_WEB_ORIGINS": "http://staging.example.test"},
        {"EAZY_WEB_ORIGINS": "*"},
        {"EAZY_WEB_ORIGINS": "https://localhost"},
        {"EAZY_WEB_ORIGINS": "https://127.0.0.1"},
        {"EAZY_WEB_ORIGINS": "https://192.168.1.1"},
        {"EAZY_WEB_ORIGINS": "https://host.local"},
        {"EAZY_WEB_ORIGINS": "https://user@staging.example.test"},
        {"EAZY_WEB_ORIGINS": "https://staging.example.test/path"},
        {"EAZY_WEB_ORIGINS": "https://staging.example.test?token=not-a-secret"},
        {"EAZY_WEB_ORIGINS": ""},
    ],
)
def test_staging_rejects_unsafe_or_incomplete_configuration(change):
    with pytest.raises(ValidationError):
        staging(**change)


@pytest.mark.parametrize(
    "name",
    [
        "FIREBASE_AUTH_EMULATOR_HOST",
        "FIRESTORE_EMULATOR_HOST",
        "FIREBASE_DATABASE_EMULATOR_HOST",
        "FIREBASE_STORAGE_EMULATOR_HOST",
        "DATASTORE_EMULATOR_HOST",
        "GOOGLE_APPLICATION_CREDENTIALS",
        "CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE",
    ],
)
@pytest.mark.parametrize("value", ["", "127.0.0.1:1234"])
def test_staging_rejects_ambient_switches_even_when_explicit_values_override_them(
    monkeypatch, name, value
):
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError):
        staging()
    assert os.environ[name] == value  # Never silently clear process-global SDK switches.


@pytest.mark.parametrize(
    "name",
    [
        "EAZY_STAGING_PROJECT_ID",
        "EAZY_RTDB_PROJECT_ID",
        "EAZY_RTDB_URL",
        "EAZY_RUNTIME_SERVICE_ACCOUNT",
    ],
)
def test_local_rejects_cloud_configuration(name):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **{name: staging_values()[name]})


def test_staging_load_does_not_merge_local_dotenv(monkeypatch):
    for name, value in staging_values().items():
        monkeypatch.setenv(name, str(value))
    assert load_settings().auth_host is None
    monkeypatch.setenv("FIREBASE_STORAGE_EMULATOR_HOST", "never-log-config-value")
    with pytest.raises(RuntimeError) as error:
        load_settings()
    assert "never-log" not in str(error.value)


@pytest.mark.parametrize(
    "adapter", [FirebaseIdentityAdapter, FirestoreManagementRepository, RtdbProjection]
)
def test_local_adapters_cannot_be_selected_with_cloud_settings(adapter):
    with pytest.raises(ValueError):
        adapter(staging())


@pytest.mark.parametrize(
    "codepoint",
    [0x85, 0xA0, 0x1680, *range(0x2000, 0x200B), 0x2028, 0x2029, 0x202F, 0x205F, 0x3000],
    ids=lambda code: f"U+{code:04X}",
)
@pytest.mark.parametrize(
    "template",
    [
        "{}https://staging.example.test",
        "https://staging.example.test{}",
        "https://staging.example.test{}, https://review.example.test",
        "https://staging.example.test,{}https://review.example.test",
        "https://staging.exa{}mple.test",
    ],
    ids=["leading", "trailing", "before-comma", "after-comma", "embedded-host"],
)
def test_staging_rejects_unicode_whitespace_before_any_normalization(
    monkeypatch, codepoint, template
):
    raw = template.format(chr(codepoint))
    constructor = Mock(side_effect=AssertionError("Unicode whitespace cannot initialize adapters"))
    for name in (
        "CloudRuntime",
        "CloudIdentityAdapter",
        "CloudFirestoreRepository",
        "CloudRtdbProjection",
        "FirebaseIdentityAdapter",
        "FirestoreManagementRepository",
        "RtdbProjection",
    ):
        monkeypatch.setattr("eazy.main." + name, constructor)
    with pytest.raises(ValidationError):
        staging(EAZY_WEB_ORIGINS=raw)
    for name, value in staging_values(EAZY_WEB_ORIGINS=raw).items():
        monkeypatch.setenv(name, str(value))
    with pytest.raises(RuntimeError, match="Invalid settings"):
        load_settings()
    with pytest.raises(RuntimeError, match="Invalid settings"):
        create_app()
    constructor.assert_not_called()


@pytest.mark.parametrize(
    "raw",
    [
        ",https://staging.example.test",
        "https://staging.example.test,",
        "https://staging.example.test,,https://review.example.test",
        "https://staging.example.test, ,https://review.example.test",
        "https://staging.example.test:0",
        "https://staging.example.test:65536",
        "https://staging.example.test:not-a-port",
        "https://*.example.test",
        "https://@staging.example.test",
        "https://staging.example.test/",
        "https:///staging.example.test",
        "https://staging.example.test, *",
    ],
)
def test_integrated_staging_rejects_empty_ambiguous_or_malformed_origins(raw):
    with pytest.raises(ValidationError):
        staging(EAZY_WEB_ORIGINS=raw)


def test_duplicate_exact_origins_do_not_broaden_preflight_permission():
    origin = "https://staging.example.test"
    config = staging(EAZY_WEB_ORIGINS=f"{origin},{origin}")
    # Preserve the existing exact-list policy; no deduplication/canonicalization feature.
    assert config.origins == [origin, origin]
    identity = FixtureIdentity()
    with TestClient(
        create_app(
            config,
            verifier=identity,
            identities=identity,
            management_repository=MemoryRepository(),
            telemetry_projection=MemoryProjection(),
        )
    ) as client:
        for supplied, status in [(origin, 200), (origin + ",https://unlisted.example.test", 400)]:
            response = client.options(
                "/api/v1/auth/verify",
                headers={"Origin": supplied, "Access-Control-Request-Method": "POST"},
            )
            assert response.status_code == status
            if status == 200:
                assert response.headers["access-control-allow-origin"] == origin
            else:
                assert "access-control-allow-origin" not in response.headers
