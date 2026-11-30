import socket

import pytest
from scripts.emulator_session import (
    HOST,
    PORTS,
    PROJECT,
    EmulatorSession,
    check_available,
    child_environment,
    validate_target,
)


def test_emulator_child_has_only_explicit_local_targets(tmp_path):
    env = child_environment(
        {
            "GOOGLE_APPLICATION_CREDENTIALS": "must-not-be-read",
            "FIREBASE_TOKEN": "must-not-be-used",
            "GOOGLE_CLOUD_PROJECT": "real-project-not-selected",
            "EAZY_STAGING_PROJECT_ID": "real-project-not-selected",
            "EAZY_RTDB_URL": "https://forbidden.example.test",
            "FIREBASE_CONFIG": "must-not-be-loaded",
            "EAZY_FINANCIAL_SIMULATION": "true",
            "EAZY_DEVICE_TELEMETRY_ENABLED": "true",
            "HTTPS_PROXY": "unchanged-proxy",
            "NO_PROXY": "unchanged-bypass-list",
        },
        tmp_path,
        tmp_path / "session",
    )
    assert env["FIREBASE_PROJECT_ID"] == env["GOOGLE_CLOUD_PROJECT"] == PROJECT
    assert "GOOGLE_APPLICATION_CREDENTIALS" not in env and "FIREBASE_TOKEN" not in env
    assert "EAZY_STAGING_PROJECT_ID" not in env and "EAZY_RTDB_URL" not in env
    assert "FIREBASE_CONFIG" not in env
    assert env["EAZY_FINANCIAL_SIMULATION"] == env["EAZY_DEVICE_TELEMETRY_ENABLED"] == "false"
    assert env["HTTPS_PROXY"] == "unchanged-proxy" and env["NO_PROXY"] == "unchanged-bypass-list"
    assert env["FIRESTORE_EMULATOR_HOST"] == "127.0.0.1:18081"


def test_ambient_dotenv_is_rejected_without_reading_it(tmp_path):
    (tmp_path / ".env").mkdir()  # A directory proves no contents can have been read.
    with pytest.raises(ValueError, match="ambient .env"):
        child_environment({}, tmp_path, tmp_path / "session")


@pytest.mark.parametrize(
    "project,host", [("real-project", HOST), (PROJECT, "0.0.0.0"), (PROJECT, "example.test")]
)
def test_emulator_cloud_or_public_target_rejected(project, host):
    with pytest.raises(ValueError):
        validate_target(project, host, PORTS)


def test_reserved_duplicate_or_missing_ports_rejected():
    validate_target(PROJECT, HOST, PORTS)
    for ports in [
        {**PORTS, "firestore": 8081},
        {**PORTS, "auth": PORTS["database"]},
        {k: v for k, v in PORTS.items() if k != "database"},
    ]:
        with pytest.raises(ValueError):
            validate_target(PROJECT, HOST, ports)


def test_probe_never_reuses_a_live_listener():
    with socket.socket() as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((HOST, 0))
        listener.listen()
        with pytest.raises(OSError):
            check_available(listener.getsockname()[1])
        assert listener.fileno() != -1


def test_recorded_session_is_never_overwritten_or_started(tmp_path):
    state = tmp_path / "recorded"
    state.mkdir()
    previous = state / "evidence.json"
    previous.write_bytes(b"previous evidence")
    session = EmulatorSession(tmp_path, state, tmp_path / "absent-cli", tmp_path / "absent-jar")
    with pytest.raises(ValueError, match="Never overwrite"):
        session.__enter__()
    assert previous.read_bytes() == b"previous evidence"
    assert not session.children
