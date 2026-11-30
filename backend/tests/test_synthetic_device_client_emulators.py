"""Actual synthetic client → verified TLS → real emulators → scoped backend reads.

Injected loss/projection interruption is separate from natural contention.
No physical measurements or browser execution are claimed by this test.
"""

import ssl
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from backend.tools.concurrency_evidence import financial_fingerprint
from device_support import binding
from simulator.device_client import Queue, UploadFailure, capture, save, send
from telemetry_support import Rig
from test_device_telemetry_emulators import tls_listener
from test_management_emulators import live  # noqa: F401

from eazy.domain import AppError
from eazy.telemetry.device_credentials import issue
from eazy.telemetry.device_service import DeviceTelemetryService
from eazy.telemetry.rtdb import RtdbProjection

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


def test_synthetic_queue_tls_partial_commit_replay_scope_and_projection(
    live,  # noqa: F811
    tmp_path,
    monkeypatch,
):
    normal, repository, actors = live
    rig = Rig(
        repository,
        normal.app.state.telemetry_projection,
        uid=actors["owner"][0],
        at=datetime.now(UTC) - timedelta(seconds=30),
    )
    token = issue(
        rig.management, rig.owner, rig.device["id"], binding(rig), binding(rig), synthetic=True
    )
    queue = capture(binding(rig), binding(rig), 5, 1)
    path = tmp_path / "synthetic-only-queue.json"
    save(path, queue)
    original = path.read_bytes()
    before = financial_fingerprint(repository)
    ingestion = DeviceTelemetryService.ingest_event
    advancement = RtdbProjection.advance
    interrupted = False
    projection_interrupted = False

    def lose_after_commit(self, credential, batch, event, now):
        nonlocal interrupted
        result = ingestion(self, credential, batch, event, now)
        if event.sequence == 2 and not interrupted:
            interrupted = True
            raise AppError(
                "INJECTED_RESPONSE_LOSS", "Injected failure after durable commit.", 503, True
            )
        return result

    def fail_projection_once(self, reading):
        nonlocal projection_interrupted
        if reading["binding_id"] == binding(rig) and not projection_interrupted:
            projection_interrupted = True
            raise TimeoutError("Injected projection interruption")
        return advancement(self, reading)

    monkeypatch.setattr(DeviceTelemetryService, "ingest_event", lose_after_commit)
    monkeypatch.setattr(RtdbProjection, "advance", fail_projection_once)
    with tls_listener(tmp_path) as (endpoint, trust):
        with httpx.Client(verify=ssl.create_default_context(), timeout=10) as untrusted:
            with pytest.raises(httpx.ConnectError):
                untrusted.get(endpoint + "/api/v1/health")
        with httpx.Client(verify=trust, timeout=20, follow_redirects=False) as client:
            with pytest.raises(UploadFailure) as failed:
                send(queue, endpoint, token, client)
            assert failed.value.status == 503 and path.read_bytes() == original
            accepted_before_retry = rig.records("acceptedReadings")
            assert len([r for r in accepted_before_retry if r["binding_id"] == binding(rig)]) == 2
            restarted = Queue.model_validate_json(path.read_bytes())
            result = send(restarted, endpoint, token, client)
            assert [a.quality for a in result.acks] == [
                "DUPLICATE",
                "DUPLICATE",
                "DUPLICATE",
                "ACCEPTED",
                "STATUS_RECORDED",
            ]
            assert result.projection_status == "PENDING" and result.pending() is None
            save(path, result)
            recovered = send(
                Queue.model_validate_json(path.read_bytes()), endpoint, token, client, replay=True
            )
            assert all(a.quality == "DUPLICATE" for a in recovered.acks)
            assert recovered.projection_status == "SYNCED"
            save(path, recovered)
    readings = [r for r in rig.records("acceptedReadings") if r["binding_id"] == binding(rig)]
    assert len(readings) == 3
    assert all(
        r["data_origin"] == "SYNTHETIC_TEST" and r["billing_eligible"] is False for r in readings
    )
    point = rig.point["id"]
    prefix = f"/api/v1/monitoring-points/{point}"
    view = normal.get(prefix + "/live", headers=actors["owner"][1])
    assert view.status_code == 200
    data = view.json()
    assert data["latest"]["sequence"] == 3 and data["latest_event"]["sensor_status"] == "NO_DATA"
    assert data["data_origin"] == "SYNTHETIC_TEST" and data["billing_eligible"] is False
    assert normal.get(prefix + "/live", headers=actors["other"][1]).status_code == 404
    assert normal.post("/api/v1/device/telemetry", json={}).status_code == 404
    invite = normal.post(
        f"/api/v1/properties/{rig.property['id']}/join-codes", json={}, headers=actors["owner"][1]
    ).json()
    request = normal.post(
        "/api/v1/join-requests", json={"code": invite["code"]}, headers=actors["tenant"][1]
    ).json()
    lease = normal.post(
        f"/api/v1/join-requests/{request['id']}/approve",
        json={"monitoring_point_ids": [point]},
        headers=actors["owner"][1],
    ).json()
    for suffix in ("/live", "/usage"):
        assert normal.get(prefix + suffix, headers=actors["tenant"][1]).status_code == 200
    ended = normal.post(
        f"/api/v1/tenancies/{lease['id']}/end",
        json={"expected_version": 1, "reason": "Synthetic scope test ended"},
        headers=actors["owner"][1],
    )
    assert ended.status_code == 200
    for suffix in ("/live", "/usage"):
        assert normal.get(prefix + suffix, headers=actors["tenant"][1]).status_code == 404
    assert financial_fingerprint(repository) == before
    assert not [r for r in rig.records("usageAggregates") if r["monitoring_point_id"] == point]
    preview = normal.get(prefix + "/billing/preview", headers=actors["owner"][1])
    assert preview.status_code == 200 and preview.json()["observed_kwh"] is None
