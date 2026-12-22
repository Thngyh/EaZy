"""Synthetic-client durability/ACK contracts; MockTransport is not HTTPS evidence."""

import hashlib
import json

import httpx
import pytest
from device_support import batch, event
from management_support import MemoryRepository
from pydantic import SecretStr, ValidationError
from simulator.device_client import Queue, UploadFailure, endpoint_url, save, send, wire_batch
from telemetry_support import MemoryProjection, Rig

from eazy.telemetry.device_models import DeviceBatch


@pytest.fixture
def queued():
    rig = Rig(MemoryRepository(), MemoryProjection())
    queue = Queue(batch=DeviceBatch.model_validate(batch(rig, event(rig))))
    credential = SecretStr("eazy_dt1." + rig.device["id"] + "." + "A" * 43)
    ack = {
        "binding_id": queue.batch.binding_id,
        "energy_epoch": queue.batch.energy_epoch,
        "projection_status": "PENDING",
        "acks": [
            {
                "sequence": 0,
                "quality": "ACCEPTED",
                "reading_id": hashlib.sha256(
                    f"{rig.device['id']}:{queue.batch.energy_epoch}:0".encode()
                ).hexdigest(),
            }
        ],
    }
    return queue, credential, ack


@pytest.mark.parametrize("status", [401, 403, 409, 429, 503])
def test_failed_upload_keeps_original_durable_pending_batch(tmp_path, queued, status):
    queue, credential, _ = queued
    path = tmp_path / "queue.json"
    save(path, queue)
    original = path.read_bytes()
    sent = []

    def handle(request):
        sent.append(json.loads(request.content))
        return httpx.Response(
            status, headers={"Retry-After": "60"}, json={"error": {"code": "TEST"}}
        )

    with httpx.Client(transport=httpx.MockTransport(handle)) as transport:
        with pytest.raises(UploadFailure) as failed:
            send(queue, "https://127.0.0.1:18443", credential, transport)
    assert failed.value.status == status and failed.value.retry_after == 60
    assert path.read_bytes() == original
    restarted = Queue.model_validate_json(original)
    assert wire_batch(restarted.pending()) == sent[0] == wire_batch(queue.batch)
    assert sent[0]["events"][0]["measured_at"].endswith("+08:00")
    assert credential.get_secret_value() not in original.decode()


def test_lost_response_can_replay_original_payload_and_record_actual_duplicate_ack(
    tmp_path, queued
):
    queue, credential, ack = queued
    path = tmp_path / "queue.json"
    save(path, queue)
    sent = []

    def lose(request):
        sent.append(request.content)
        raise httpx.ReadTimeout("Deliberately lost test response", request=request)

    with httpx.Client(transport=httpx.MockTransport(lose)) as transport:
        with pytest.raises(httpx.ReadTimeout):
            send(queue, "https://127.0.0.1:18443", credential, transport)
    duplicate = {
        **ack,
        "acks": [{**ack["acks"][0], "quality": "DUPLICATE", "original_quality": "ACCEPTED"}],
    }

    def replay(request):
        sent.append(request.content)
        return httpx.Response(200, json=duplicate)

    with httpx.Client(transport=httpx.MockTransport(replay)) as transport:
        result = send(
            Queue.model_validate_json(path.read_bytes()),
            "https://127.0.0.1:18443",
            credential,
            transport,
        )
    assert sent[0] == sent[1]
    assert result.pending() is None and result.projection_status == "PENDING"
    save(path, result)
    assert Queue.model_validate_json(path.read_bytes()).acks[0].quality == "DUPLICATE"


@pytest.mark.parametrize(
    "bad", ["binding", "epoch", "missing", "sequence", "reading", "duplicate-without-original"]
)
def test_mismatched_or_incomplete_ack_cannot_advance_queue(queued, bad):
    queue, credential, ack = queued
    if bad == "binding":
        ack["binding_id"] = "f" * 32
    elif bad == "epoch":
        ack["energy_epoch"] = "f" * 32
    elif bad == "missing":
        ack["acks"] = []
    elif bad == "sequence":
        ack["acks"][0]["sequence"] = 1
    elif bad == "reading":
        ack["acks"][0]["reading_id"] = "f" * 64
    else:
        ack["acks"][0]["quality"] = "DUPLICATE"
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=ack))
    ) as transport:
        with pytest.raises(ValueError):
            send(queue, "https://127.0.0.1:18443", credential, transport)
    assert queue.pending() == queue.batch and not queue.acks


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://127.0.0.1:18443",
        "https://0.0.0.0:18443",
        "https://8.8.8.8:18443",
        "https://127.0.0.1:18443/path",
        "https://127.0.0.1:18443?",
        "https://127.0.0.1:18443#fragment",
        "https://127.0.0.1:18443/",
    ],
)
def test_no_cloud_http_or_ambiguous_ingress_endpoint(endpoint):
    with pytest.raises(ValueError):
        endpoint_url(endpoint)


def test_queue_rejects_accidental_credential_field(queued):
    queue, _, _ = queued
    with pytest.raises(ValidationError):
        Queue.model_validate({**queue.model_dump(mode="json"), "token": "never-store"})
