"""Canonical stack policy: Local-only, isolated device listener and original user auth."""

from ipaddress import IPv4Address
from unittest.mock import Mock

import pytest
from cloud_support import clean_cloud_environment, staging
from fastapi.testclient import TestClient
from management_support import FixtureIdentity, MemoryRepository
from pydantic import ValidationError
from telemetry_support import MemoryProjection

from eazy.config import Settings
from eazy.main import create_app

PEERS = frozenset({IPv4Address("127.0.0.1")})


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    clean_cloud_environment(monkeypatch)


@pytest.mark.parametrize("profile", ["development", "test"])
def test_local_opt_in_never_exposes_ingress_on_user_api(profile):
    settings = Settings(_env_file=None, EAZY_ENV=profile, EAZY_DEVICE_TELEMETRY_ENABLED=True)
    identity = FixtureIdentity()
    with TestClient(
        create_app(
            settings,
            verifier=identity,
            identities=identity,
            management_repository=MemoryRepository(),
            telemetry_projection=MemoryProjection(),
        )
    ) as client:
        assert client.post("/api/v1/device/telemetry", json={}).status_code == 404
        assert client.get("/api/v1/me").status_code == 401
        assert client.get("/api/v1/health").json()["firebase_mode"] == "emulators"


def test_local_default_is_off_and_disabled_listener_fails_before_adapters(monkeypatch):
    forbidden = Mock(side_effect=AssertionError("No adapter may be initialized"))
    monkeypatch.setattr("eazy.main.FirebaseIdentityAdapter", forbidden)
    settings = Settings(_env_file=None)
    assert settings.device_telemetry_enabled is False
    with pytest.raises(ValueError):
        create_app(settings, device_peers=PEERS)
    forbidden.assert_not_called()


def test_staging_and_production_cannot_enable_device_ingress():
    with pytest.raises(ValidationError):
        staging(EAZY_DEVICE_TELEMETRY_ENABLED=True)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, EAZY_ENV="production", EAZY_DEVICE_TELEMETRY_ENABLED=True)
    # Even a deliberately copied object cannot bypass composition's Local check.
    copied = staging().model_copy(update={"device_telemetry_enabled": True})
    with pytest.raises(ValueError):
        create_app(copied, device_peers=PEERS)
    copied_local = Settings(_env_file=None).model_copy(
        update={"environment": "production", "device_telemetry_enabled": True}
    )
    with pytest.raises(ValueError):
        create_app(copied_local, device_peers=PEERS)


def test_device_listener_has_no_firebase_user_accounts_or_normal_api(monkeypatch):
    forbidden = Mock(side_effect=AssertionError("Device listener must not initialize Auth"))
    monkeypatch.setattr("eazy.main.FirebaseIdentityAdapter", forbidden)
    settings = Settings(_env_file=None, EAZY_ENV="test", EAZY_DEVICE_TELEMETRY_ENABLED=True)
    app = create_app(
        settings,
        device_peers=PEERS,
        management_repository=MemoryRepository(),
        telemetry_projection=MemoryProjection(),
    )
    with TestClient(app, base_url="https://testserver", client=("127.0.0.1", 12345)) as client:
        for path in (
            "/docs",
            "/redoc",
            "/openapi.json",
            "/api/v1/health",
            "/api/v1/me",
            "/api/v1/account",
            "/api/v1/properties",
            "/api/v1/wallets/personal",
        ):
            response = client.get(path)
            assert response.status_code == 404
            assert response.headers["Cache-Control"] == "no-store"
        assert client.post("/api/v1/device/telemetry", json={}).status_code == 401
        assert app.state.accounts is None
    forbidden.assert_not_called()
