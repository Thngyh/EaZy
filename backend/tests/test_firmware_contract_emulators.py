"""Real C++ encoder/ACK core, Python verified TLS and actual local emulators.

This verifies the portable firmware contract, not ESP32 networking or SD hardware.
The source is compiled here; actual server receipts are passed to the C++ core.
"""

import json
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pytest
from backend.tools.concurrency_evidence import financial_fingerprint
from device_support import binding
from telemetry_support import Rig
from test_device_telemetry_emulators import tls_listener
from test_management_emulators import live  # noqa: F401

from eazy.domain import AppError
from eazy.telemetry.device_credentials import issue
from eazy.telemetry.device_models import BatchAck, DeviceBatch
from eazy.telemetry.device_service import DeviceTelemetryService

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


def test_cpp_queue_wire_real_tls_lost_response_and_exact_server_ack(
    live,  # noqa: F811
    tmp_path,
    monkeypatch,
):
    normal, repository, actors = live
    root = Path(__file__).resolve().parents[2]
    binary = str(tmp_path / "portable-firmware")
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-Wpedantic",
            "-I" + str(root / "firmware/include"),
            str(root / "firmware/src/telemetry.cpp"),
            str(root / "firmware/src/queue.cpp"),
            str(root / "firmware/tests/host.cpp"),
            "-lcrypto",
            "-o",
            binary,
        ],
        check=True,
        capture_output=True,
        timeout=60,
    )
    now = datetime.now(UTC)
    rig = Rig(
        repository,
        normal.app.state.telemetry_projection,
        uid=actors["owner"][0],
        at=now - timedelta(seconds=30),
    )
    token = issue(
        rig.management, rig.owner, rig.device["id"], binding(rig), binding(rig), synthetic=True
    )
    times = [
        (now - timedelta(seconds=10 - i))
        .astimezone(ZoneInfo("Asia/Kuala_Lumpur"))
        .isoformat(timespec="seconds")
        for i in range(5)
    ]
    command = [binary, "--wire", rig.device["id"], binding(rig), *times]
    body = subprocess.check_output(command, text=True, timeout=10)
    batch = DeviceBatch.model_validate_json(body)
    assert [e.sequence for e in batch.events] == list(range(5))
    before = financial_fingerprint(repository)
    original = DeviceTelemetryService.ingest_event
    lost = False

    def lose_once(self, credential, submitted, event, at):
        nonlocal lost
        result = original(self, credential, submitted, event, at)
        if event.sequence == 2 and not lost:
            lost = True
            raise AppError(
                "INJECTED_LOSS", "Injected response loss after durable commit.", 503, True
            )
        return result

    monkeypatch.setattr(DeviceTelemetryService, "ingest_event", lose_once)

    def verify_cpp_ack(data):
        receipt = BatchAck.model_validate(data)
        rows = [
            f"{receipt.schema_version} {receipt.binding_id} {receipt.energy_epoch} "
            f"{receipt.projection_status} {len(receipt.acks)}"
        ]
        rows.extend(
            f"{a.sequence} {a.reading_id} {a.quality} {a.original_quality or '-'}"
            for a in receipt.acks
        )
        result = subprocess.run(
            [binary, "--ack", *command[2:]],
            input="\n".join(rows) + "\n",
            text=True,
            capture_output=True,
            timeout=10,
        )
        assert result.returncode == 0, result.stdout
        return json.loads(result.stdout)

    with tls_listener(tmp_path) as (endpoint, trust):
        with httpx.Client(verify=trust, timeout=20, follow_redirects=False) as client:
            headers = {
                "Authorization": "Bearer " + token.get_secret_value(),
                "Content-Type": "application/json",
            }
            failed = client.post(
                endpoint + "/api/v1/device/telemetry", content=body, headers=headers
            )
            assert failed.status_code == 503 and lost
            assert (
                len([r for r in rig.records("acceptedReadings") if r["binding_id"] == binding(rig)])
                == 2
            )
            assert subprocess.check_output(command, text=True, timeout=10) == body
            response = client.post(
                endpoint + "/api/v1/device/telemetry", content=body, headers=headers
            )
            assert response.status_code == 200
            assert [r["quality"] for r in response.json()["acks"]] == [
                "DUPLICATE",
                "DUPLICATE",
                "DUPLICATE",
                "ACCEPTED",
                "STATUS_RECORDED",
            ]
            assert verify_cpp_ack(response.json()) == {
                "accepted": True,
                "remaining": 0,
                "pending": False,
                "halted": False,
                "next_sequence": 5,
            }
            duplicate = client.post(
                endpoint + "/api/v1/device/telemetry", content=body, headers=headers
            )
            assert duplicate.status_code == 200
            assert all(a["quality"] == "DUPLICATE" for a in duplicate.json()["acks"])
            assert verify_cpp_ack(duplicate.json())["remaining"] == 0
    readings = [r for r in rig.records("acceptedReadings") if r["binding_id"] == binding(rig)]
    assert len(readings) == 3
    assert all(
        r["data_origin"] == "SYNTHETIC_TEST" and r["billing_eligible"] is False for r in readings
    )
    view = normal.get(
        f"/api/v1/monitoring-points/{rig.point['id']}/live", headers=actors["owner"][1]
    )
    assert view.status_code == 200 and view.json()["latest_event"]["sensor_status"] == "NO_DATA"
    assert financial_fingerprint(repository) == before
