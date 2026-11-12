"""Device v4-A end to end over a real TLS socket and Firebase Emulators."""

import socket
import ssl
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from threading import Thread

import httpx
import pytest
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from device_support import PEER, URL, batch, binding, config, credentials, event
from telemetry_support import Rig
from test_management_emulators import live  # noqa: F401

from eazy.device_listener import server_config
from eazy.domain import AppError
from eazy.telemetry.device_credentials import CREDENTIALS, revoke
from eazy.telemetry.device_service import DeviceTelemetryService
from eazy.telemetry.rtdb import RtdbProjection

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]
FINANCIAL = (
    "wallets",
    "walletTransactions",
    "walletOperations",
    "ledgerTransactions",
    "financialAuditEvents",
    "financialDecisions",
)


def write_test_certificate(path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "EaZy TLS test")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(hours=1))
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(PEER)]), critical=False)
        .sign(key, hashes.SHA256())
    )
    cert_file, key_file = path / "test-cert.pem", path / "test-key.pem"
    cert_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_file.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    return cert_file, key_file


@contextmanager
def tls_listener(path):
    cert, key = write_test_certificate(path)
    trust = ssl.create_default_context(cafile=str(cert))
    with socket.socket() as listener:
        listener.bind((str(PEER), 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(server_config(config(), PEER, port, frozenset({PEER}), cert, key))
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(0.02)
            assert server.started
            assert server.config.ssl.minimum_version == ssl.TLSVersion.TLSv1_2
            yield f"https://{PEER}:{port}", trust
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            assert not thread.is_alive()


def test_tls_v3_replay_projection_and_financial_isolation(live, tmp_path, monkeypatch):  # noqa: F811
    normal, repository, actors = live
    projection = RtdbProjection(config())
    at = datetime.now(UTC).replace(microsecond=0) - timedelta(minutes=3)
    rig = Rig(repository, projection, uid=actors["owner"][0], at=at)
    headers = credentials(rig)
    bid, pid = binding(rig), rig.point["id"]
    user_headers = actors["owner"][1]
    preview_path = f"/api/v1/monitoring-points/{pid}/billing/preview"

    def preview():
        response = normal.get(preview_path, headers=user_headers)
        assert response.status_code == 200, response.text
        return {k: v for k, v in response.json().items() if k != "calculated_at"}

    def financial():
        return {collection: rig.records(collection) for collection in FINANCIAL}

    def by_point(collection):
        return repository.run(lambda tx: tx.find(collection, {"monitoring_point_id": pid}))

    original_ingest = DeviceTelemetryService.ingest_event
    interrupted = False

    def lose_ack(self, credential, batch, event, now):
        nonlocal interrupted
        ack = original_ingest(self, credential, batch, event, now)
        if event.sequence == 10 and not interrupted:
            interrupted = True
            raise AppError("TEST_INTERRUPTION", "Injected interruption after commit.", 503, True)
        return ack

    original_advance = RtdbProjection.advance
    failed_projection = False

    def fail_projection_once(self, reading):
        nonlocal failed_projection
        if reading["binding_id"] == bid and not failed_projection:
            failed_projection = True
            raise TimeoutError("Injected RTDB projection interruption")
        return original_advance(self, reading)

    monkeypatch.setattr(DeviceTelemetryService, "ingest_event", lose_ack)
    monkeypatch.setattr(RtdbProjection, "advance", fail_projection_once)
    before_preview, before_financial = preview(), financial()
    snapshots = [
        event(rig, 1, "WARMUP"),
        *[event(rig, i, energy="0.123" if i < 15 else "0.124") for i in range(2, 20)],
        event(rig, 20, "INVALID"),
        event(rig, 21, "NO_DATA"),
    ]
    payload = batch(rig, *snapshots)
    with tls_listener(tmp_path) as (url, trust):
        with pytest.raises(httpx.ConnectError, match="CERTIFICATE_VERIFY_FAILED"):
            httpx.post(url + URL, json=payload, trust_env=False, timeout=5)
        with pytest.raises(httpx.ConnectError, match="CERTIFICATE_VERIFY_FAILED"):
            httpx.post(
                url.replace(str(PEER), "localhost") + URL,
                verify=trust,
                json=payload,
                trust_env=False,
                timeout=5,
            )
        with httpx.Client(base_url=url, verify=trust, trust_env=False, timeout=60) as device:
            for actor in ("owner", "tenant"):
                assert device.post(URL, json=payload, headers=actors[actor][1]).status_code == 401
            assert device.post(URL, json=payload, headers=headers).status_code == 503
            assert len(by_point("acceptedReadings")) == 9
            assert projection.read(pid, bid) is None

            retry = device.post(URL, json=payload, headers=headers)
            assert retry.status_code == 200, retry.text
            acks = retry.json()["acks"]
            assert [ack["quality"] for ack in acks] == (
                ["DUPLICATE"] * 10 + ["ACCEPTED"] * 9 + ["STATUS_RECORDED"] * 2
            )
            assert acks[0]["original_quality"] == "STATUS_RECORDED"
            assert retry.json()["projection_status"] == "PENDING"
            assert projection.read(pid, bid) is None
            checkpoints = by_point("energyCheckpoints")
            assert len(checkpoints) == 18
            assert sum("BASELINE" in row["flags"] for row in checkpoints) == 1
            status = by_point("deviceTelemetryEvents")
            assert {row["sensor_status"] for row in status} == {"WARMUP", "INVALID", "NO_DATA"}
            assert all(row["measurements"] is None for row in status)
            assert all(row["billing_eligible"] is False for row in checkpoints)
            aggregates = by_point("pilotUsageAggregates")

            def resend(_):
                response = device.post(URL, json=batch(rig, snapshots[-3]), headers=headers)
                assert response.status_code == 200, response.text
                return response.json()["acks"][0]["quality"]

            with ThreadPoolExecutor(max_workers=2) as pool:
                assert list(pool.map(resend, range(2))) == ["DUPLICATE", "DUPLICATE"]
            assert by_point("pilotUsageAggregates") == aggregates
            assert projection.read(pid, bid)["sequence"] == 19
            older = next(row for row in by_point("acceptedReadings") if row["sequence"] == 2)
            projection.advance(older)
            assert projection.read(pid, bid)["sequence"] == 19

            live_path = f"/api/v1/monitoring-points/{pid}/live"
            current = normal.get(live_path, headers=user_headers).json()
            assert current["latest_event"]["sensor_status"] == "NO_DATA"
            assert current["latest"]["power_w"] == "12.4"
            assert current["latest"]["frequency_hz"] == "50.0"
            assert current["projection_status"] == "SYNCED"
            assert current["provenance"] == "PZEM_PILOT" and current["simulation"] is False
            assert current["billing_eligible"] is False and current["supply_state"] == "UNKNOWN"
            assert normal.get(live_path, headers=actors["tenant"][1]).status_code == 404

            resume = batch(rig, event(rig, 22, energy="0.125"))
            with ThreadPoolExecutor(max_workers=2) as pool:
                responses = list(
                    pool.map(lambda _: device.post(URL, json=resume, headers=headers), range(2))
                )
            # The emulator can time out competing transactions. Replay the original
            # event after contention has cleared, just as a disconnected client would.
            qualities = []
            for response in responses:
                if response.status_code == 503:
                    assert response.json()["error"]["retryable"] is True
                    response = device.post(URL, json=resume, headers=headers)
                assert response.status_code == 200, response.text
                qualities.append(response.json()["acks"][0]["quality"])
            assert sorted(qualities) == ["ACCEPTED", "DUPLICATE"]
            assert len(by_point("energyCheckpoints")) == 19
            usage = normal.get(
                f"/api/v1/monitoring-points/{pid}/usage", headers=user_headers
            ).json()
            assert usage["provenance"] == "PZEM_PILOT"
            assert any(row["has_gaps"] for row in usage["items"])
            assert not by_point("usageAggregates") and not by_point("energyEpochs")
            assert preview() == before_preview and financial() == before_financial

            rig.at = datetime.now(UTC)
            rig.point = rig.management.bind_device(rig.owner, pid, None, rig.point["version"])
            assert device.post(URL, json=payload, headers=headers).status_code == 409
            assert revoke(rig.management, rig.owner, rig.device["id"])
            assert device.post(URL, json=payload, headers=headers).status_code == 401
            credential_doc = (
                f"http://{config().firestore_host}/v1/projects/{config().project_id}/"
                f"databases/(default)/documents/{CREDENTIALS}/{rig.device['id']}"
            )
            assert httpx.get(credential_doc, headers=user_headers, timeout=5).status_code == 403
