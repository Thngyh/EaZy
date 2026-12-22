"""Container-entrypoint contracts; subprocess HTTP uses synthetic cloud doubles only."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import Mock

import httpx
import pytest
from cloud_support import clean_cloud_environment, staging_values

from eazy import staging_runtime


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    clean_cloud_environment(monkeypatch)
    monkeypatch.delenv("PORT", raising=False)


def configure(monkeypatch, **changes):
    for key, value in staging_values(**changes).items():
        monkeypatch.setenv(key, str(value))


@pytest.mark.parametrize(
    "value,expected", [(None, 8080), ("1", 1), ("65535", 65535), ("9123", 9123)]
)
def test_port(value, expected):
    assert staging_runtime.server_port(value) == expected


@pytest.mark.parametrize("value", ["", "0", "-1", "65536", "1.0", " 8080", "8080\n", "８０８０"])
def test_invalid_port(value):
    with pytest.raises(ValueError):
        staging_runtime.server_port(value)


@pytest.mark.parametrize("profile", [None, "development", "test", "production"])
def test_launcher_never_falls_back_to_local(monkeypatch, profile, capsys):
    if profile is not None:
        monkeypatch.setenv("EAZY_ENV", profile)
    run = Mock(side_effect=AssertionError("Server must not start"))
    monkeypatch.setattr(staging_runtime.uvicorn, "run", run)
    with pytest.raises(SystemExit, match="2"):
        staging_runtime.main()
    assert capsys.readouterr().err == "Staging startup configuration is invalid.\n"
    run.assert_not_called()


@pytest.mark.parametrize(
    "changes",
    [
        {"EAZY_STAGING_PROJECT_ID": "mismatch"},
        {"EAZY_RTDB_URL": "http://localhost:9000"},
        {"EAZY_FINANCIAL_SIMULATION": True},
        {"EAZY_DEVICE_TELEMETRY_ENABLED": True},
        {"FIREBASE_AUTH_EMULATOR_HOST": ""},
        {"GOOGLE_APPLICATION_CREDENTIALS": "redacted-credential-path"},
        {"EAZY_RUNTIME_SERVICE_ACCOUNT": "redacted-invalid-identity"},
        {"PORT": "65536"},
    ],
)
def test_invalid_settings_exit_without_printing_values(monkeypatch, changes, capsys):
    configure(monkeypatch, **changes)
    run = Mock(side_effect=AssertionError("No SDK or HTTP listener"))
    monkeypatch.setattr(staging_runtime.uvicorn, "run", run)
    with pytest.raises(SystemExit, match="2"):
        staging_runtime.main()
    assert capsys.readouterr().err == "Staging startup configuration is invalid.\n"
    run.assert_not_called()


def test_launcher_binds_injected_port_without_reload(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setenv("PORT", "9123")
    run = Mock()
    monkeypatch.setattr(staging_runtime.uvicorn, "run", run)
    staging_runtime.main()
    run.assert_called_once_with(
        staging_runtime.create_staging_app,
        factory=True,
        host="0.0.0.0",
        port=9123,
        access_log=False,
        log_config=None,
        proxy_headers=False,
    )


def test_real_tcp_listener_with_fully_mocked_cloud(tmp_path):
    """Actual Uvicorn process/PORT, not an image build or genuine Firebase readiness."""
    harness = tmp_path / "mocked_runtime.py"
    harness.write_text(
        """from unittest.mock import Mock
import google.auth
import requests.sessions
import eazy.main
from management_support import FixtureIdentity, MemoryRepository
from telemetry_support import MemoryProjection
from eazy.staging_runtime import main

def forbidden(*args, **kwargs):
    raise AssertionError("Cloud network access forbidden in this smoke test")
google.auth.default = forbidden
requests.sessions.Session.request = forbidden
identity = FixtureIdentity()
identity.close = Mock()
repository = MemoryRepository()
repository.close = Mock()
eazy.main.CloudRuntime = Mock(return_value=Mock())
eazy.main.CloudIdentityAdapter = Mock(return_value=identity)
eazy.main.FirebaseAccountTokenVerifier = Mock(return_value=identity)
eazy.main.VerifiedAccountRoles = Mock(return_value=identity)
eazy.main.CloudFirestoreRepository = Mock(return_value=repository)
eazy.main.CloudRtdbProjection = Mock(return_value=MemoryProjection())
main()
"""
    )
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        port = reserved.getsockname()[1]
    root = Path(__file__).resolve().parents[1]
    env = {
        **os.environ,
        **{key: str(value) for key, value in staging_values().items()},
        "PORT": str(port),
        "PYTHONPATH": os.pathsep.join([str(root / "src"), str(root / "tests")]),
    }
    process = subprocess.Popen(
        [sys.executable, str(harness)], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=5) as api:
            deadline = time.monotonic() + 10
            while True:
                assert process.poll() is None, "Mocked runtime exited before opening PORT"
                try:
                    response = api.get("/api/v1/health", timeout=0.5)
                    break
                except httpx.TransportError:
                    if time.monotonic() >= deadline:
                        pytest.fail("Mocked runtime did not bind injected PORT in 10 seconds")
                    time.sleep(0.05)
            assert response.status_code == 200
            assert response.json() == {
                "status": "ok",
                "environment": "staging",
                "firebase_mode": "cloud",
                "project_id": staging_values()["FIREBASE_PROJECT_ID"],
            }
            assert api.get("/api/v1/me").status_code == 401
            headers = {"Authorization": "Bearer owner-a"}
            blocked = api.get("/api/v1/wallets/personal", headers=headers)
            assert blocked.status_code == 403
            assert blocked.json()["error"]["code"] == "SIMULATION_DISABLED"
            assert api.post("/api/v1/device/telemetry", json={}).status_code == 404
    finally:
        process.terminate()
        try:
            process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate(timeout=5)
