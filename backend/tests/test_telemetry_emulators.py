"""Real emulator persistence, sequence races, RTDB CAS and same-token revocation."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from simulator.run import FailOnceProjection
from telemetry_support import Rig
from test_management_emulators import live  # noqa: F401

from eazy.config import Settings
from eazy.domain import Principal, Role
from eazy.management.firestore import FirestoreManagementRepository
from eazy.telemetry.rtdb import RtdbProjection
from eazy.telemetry.service import TelemetryService

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


def test_real_acceptance_concurrency_restart_and_projection_recovery(live):  # noqa: F811
    client, repository, actors = live
    config = Settings(_env_file=None, EAZY_ENV="test")
    projection = RtdbProjection(config)
    rig = Rig(
        repository,
        FailOnceProjection(projection),
        uid=actors["owner"][0],
        at=datetime.now(UTC).replace(second=0, microsecond=0) - timedelta(minutes=1),
    )
    row = rig.row()
    # First write commits to Firestore, then synthetic network failure leaves PENDING.
    result = rig.accept(row)
    assert result["quality"] == "ACCEPTED" and result["projection_status"] == "PENDING"
    assert projection.read(rig.point["id"], rig.point["active_binding_id"]) is None
    restarted_repository = FirestoreManagementRepository(config)
    try:
        restarted = TelemetryService(restarted_repository, projection, clock=lambda: rig.at)
        assert restarted.recover()["next_cursor"] is None
        assert projection.read(rig.point["id"], rig.point["active_binding_id"])["sequence"] == 0
        row = rig.row(1, "100.001")
        rig.at = row.measured_at
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: restarted.ingest_local(rig.owner, row), range(4)))
        assert sorted(r["quality"] for r in results) == [
            "ACCEPTED",
            "DUPLICATE",
            "DUPLICATE",
            "DUPLICATE",
        ]
        restarted.recover()  # Also drain a concurrently lost acknowledgement.
        accepted = repository.run(
            lambda tx: tx.find(
                "acceptedReadings", {"monitoring_point_id": rig.point["id"]}, limit=10
            )
        )
        assert len(accepted) == 2
        aggregates = repository.run(
            lambda tx: tx.find(
                "usageAggregates", {"monitoring_point_id": rig.point["id"]}, limit=10
            )
        )
        assert {r["observed_kwh"] for r in aggregates} == {"0.001"}
        # CAS protects against a delayed writer, even after restart.
        older = next(r for r in accepted if r["sequence"] == 0)
        projection.advance(older)
        assert projection.read(rig.point["id"], rig.point["active_binding_id"])["sequence"] == 1
        assert (
            client.get(
                f"/api/v1/monitoring-points/{rig.point['id']}/live", headers=actors["owner"][1]
            ).json()["projection_status"]
            == "SYNCED"
        )
    finally:
        restarted_repository.close()


def test_real_live_usage_scope_same_token_end_and_direct_rtdb_denial(live):  # noqa: F811
    client, repository, actors = live
    config = Settings(_env_file=None, EAZY_ENV="test")
    rig = Rig(
        repository,
        RtdbProjection(config),
        uid=actors["owner"][0],
        at=datetime.now(UTC) - timedelta(seconds=30),
    )
    rig.accept(rig.row(power_w="0", current_a="0"))
    tenant = Principal(actors["tenant"][0], Role.TENANT)
    invite = rig.management.create_invite(rig.owner, rig.property["id"], 24)
    request = rig.management.submit_join(tenant, invite["code"])
    urls = [f"/api/v1/monitoring-points/{rig.point['id']}/{kind}" for kind in ("live", "usage")]
    token_headers = actors["tenant"][1]
    for url in urls:
        assert client.get(url, headers=token_headers).status_code == 404
        assert client.get(url, headers=actors["other"][1]).status_code == 404
    rig.management.decide_join(rig.owner, request["id"], False, [], [])
    for url in urls:
        assert client.get(url, headers=token_headers).status_code == 404
    request = rig.management.submit_join(tenant, invite["code"])
    lease = rig.management.decide_join(rig.owner, request["id"], True, [], [rig.point["id"]])
    for url in urls:
        assert client.get(url, headers=token_headers).status_code == 200
    live_body = client.get(urls[0], headers=token_headers).json()
    assert live_body["supply_state"] == "UNKNOWN" and live_body["latest"]["power_w"] == "0"
    path = f"http://{config.database_host}/live/{rig.point['id']}/{rig.point['active_binding_id']}.json"
    token = token_headers["Authorization"].removeprefix("Bearer ")
    for params in ({"ns": config.project_id}, {"ns": config.project_id, "auth": token}):
        assert httpx.get(path, params=params, timeout=10).status_code in {401, 403}
        assert httpx.put(path, params=params, json={"power_w": "0"}, timeout=10).status_code in {
            401,
            403,
        }
    rig.management.end_tenancy(rig.owner, lease["id"], 1, "Test revocation")
    for url in urls:
        assert client.get(url, headers=token_headers).status_code == 404
    for headers in (actors["owner"][1], token_headers):
        assert (
            client.post(
                "/api/v1/device/telemetry", headers=headers, json=rig.row().model_dump(mode="json")
            ).status_code
            == 404
        )


def test_simulator_cli_real_pipeline_retry_and_invalid_fixture(live, tmp_path):  # noqa: F811
    _, repository, actors = live
    config = Settings(_env_file=None, EAZY_ENV="test")
    rig = Rig(
        repository,
        RtdbProjection(config),
        uid=actors["owner"][0],
        at=datetime.now(UTC) - timedelta(seconds=10),
    )
    root = Path(__file__).resolve().parents[2]
    command = [
        sys.executable,
        "-m",
        "simulator.run",
        "--owner-uid",
        actors["owner"][0],
        "--point-id",
        rig.point["id"],
    ]
    result = subprocess.run(
        command + ["--scenario", "network-retry", "--count", "2", "--interval-seconds", "1"],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, "Simulator process failed; no private output printed"
    assert '"quality": "DUPLICATE"' in result.stdout
    accepted = repository.run(
        lambda tx: tx.find("acceptedReadings", {"monitoring_point_id": rig.point["id"]}, limit=10)
    )
    assert len(accepted) == 2
    invalid = rig.row().model_dump(mode="json")
    invalid["voltage_v"] = "NaN"
    path = tmp_path / "invalid.jsonl"
    path.write_text(json.dumps(invalid) + "\n")
    rejected = subprocess.run(
        command + ["--file", str(path)], cwd=root, capture_output=True, timeout=30
    )
    assert rejected.returncode != 0
    denied = subprocess.run(
        [sys.executable, "-m", "simulator.run", "--owner-uid", actors["tenant"][0], "--recover"],
        cwd=root,
        capture_output=True,
        timeout=30,
    )
    assert denied.returncode != 0
