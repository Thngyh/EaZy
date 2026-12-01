"""Owned local services/fixtures for one bounded genuine browser acceptance run."""

import argparse
import functools
import json
import os
import secrets
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from datetime import UTC, datetime, timedelta
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import uuid4

import httpx
import uvicorn


def main() -> int:
    ROOT = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", required=True, type=Path)
    parser.add_argument("--browser-python", required=True, type=Path)
    parser.add_argument(
        "--control-demo",
        action="store_true",
        help="Run the explicit Local non-posting demo journey",
    )
    parser.add_argument(
        "--analysis", action="store_true", help="Run the Local advisory/inbox journey"
    )
    args = parser.parse_args()
    OUT = args.evidence_dir.resolve()
    if not OUT.is_relative_to(Path(tempfile.gettempdir()).resolve()):
        parser.error("Private synthetic evidence must stay in the OS temporary directory")
    if not args.browser_python.is_file():
        parser.error("Supply an existing browser-tool Python interpreter")
    web_root = (
        ROOT
        / "apps/flutter/build"
        / (
            "fyp2-analysis"
            if args.analysis
            else "fyp2-prepaid"
            if args.control_demo
            else "fyp2-telemetry"
        )
    )
    if not (web_root / "index.html").is_file():
        parser.error("Build the genuine main.dart Web candidate before starting acceptance")
    OUT.mkdir(mode=0o700, exist_ok=False)
    os.environ["EAZY_WEB_EVIDENCE_DIR"] = str(OUT)
    sys.path[:0] = [str(ROOT / "backend/tests"), str(ROOT)]
    from backend.tools.concurrency_evidence import financial_fingerprint
    from device_support import PEER
    from simulator.device_client import capture, save, send
    from test_device_telemetry_emulators import write_test_certificate

    from eazy.accounts.emulator import create_local_api, create_local_worker
    from eazy.config import Settings
    from eazy.device_listener import server_config
    from eazy.domain import Principal, Role
    from eazy.management.firestore import FirestoreManagementRepository
    from eazy.management.service import ManagementService
    from eazy.telemetry.device_credentials import issue

    os.environ["EAZY_ONBOARDING_LOCAL_CALLER_TOKEN"] = secrets.token_urlsafe(32)
    os.environ["EAZY_ONBOARDING_LOCAL_WORKER_URL"] = "http://127.0.0.1:18002"
    os.environ["EAZY_ONBOARDING_REGISTRATION_EPOCH"] = str(int(time.time()) - 1)
    os.environ["EAZY_WEB_ORIGINS"] = "http://127.0.0.1:8145,http://localhost:8145"
    os.environ["EAZY_DEVICE_TELEMETRY_ENABLED"] = "false"
    os.environ["EAZY_CONTROL_DEMO_ENABLED"] = "true" if args.control_demo else "false"
    os.environ["EAZY_ANALYSIS_ENABLED"] = "true" if args.analysis else "false"
    servers = []
    threads = []

    class QuietFiles(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    def start(app, port, config=None):
        with socket.socket() as check:
            check.bind(("127.0.0.1", port))
        server = uvicorn.Server(
            config
            or uvicorn.Config(
                app,
                host="127.0.0.1",
                port=port,
                access_log=False,
                log_config=None,
                proxy_headers=False,
                ws="none",
            )
        )
        thread = threading.Thread(target=server.run, daemon=True)
        server.force_exit = False
        servers.append(server)
        threads.append(thread)
        thread.start()
        deadline = time.monotonic() + 20
        while not server.started:
            if not thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("Owned service startup failed")
            time.sleep(0.05)
        return server

    static = None
    repository = None
    try:
        start(create_local_worker(), 18002)
        normal_app = create_local_api()
        start(normal_app, 18000)
        static = ThreadingHTTPServer(
            ("127.0.0.1", 8145),
            functools.partial(QuietFiles, directory=str(web_root)),
        )
        static_thread = threading.Thread(target=static.serve_forever, daemon=True)
        static_thread.start()
        seed = [
            sys.executable,
            str(ROOT / "scripts/fyp_local_demo.py"),
            "--evidence-dir",
            str(OUT / "demo"),
            "--api-port",
            "18000",
        ]
        with (OUT / "seed-private.log").open("x") as log:
            result = subprocess.run(
                seed, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=120
            )
        if result.returncode:
            raise RuntimeError("Existing FYP seed failed; inspect private local log")
        private = json.loads((OUT / "demo/private-synthetic-logins.json").read_text())

        def api(method, path, body=None, actor="owner"):
            r = httpx.request(
                method,
                "http://127.0.0.1:18000/api/v1/" + path,
                headers={"Authorization": "Bearer " + private[actor]["token"]},
                json=body,
                timeout=20,
            )
            if r.status_code not in (200, 201):
                raise RuntimeError("Synthetic API fixture failed: HTTP " + str(r.status_code))
            return r.json()

        assert api("GET", "me")["role"] == "OWNER"
        prop = api(
            "POST",
            "properties",
            {"name": "FYP synthetic pilot home", "address": "Local synthetic fixture"},
        )
        point = api(
            "POST",
            f"properties/{prop['id']}/monitoring-points",
            {"name": "Room B synthetic pilot", "prepaid_enabled": False},
        )
        hidden = api(
            "POST", f"properties/{prop['id']}/monitoring-points", {"name": "Owner-only pilot point"}
        )
        control_point = (
            api(
                "POST",
                f"properties/{prop['id']}/monitoring-points",
                {"name": "Shared fictional prepaid", "prepaid_enabled": True},
            )
            if args.control_demo
            else None
        )
        analysis_points = []
        if args.analysis:
            for name in ["Controlled history demonstration", "Statistical anomaly demonstration"]:
                analysis_points.append(
                    api(
                        "POST",
                        f"properties/{prop['id']}/monitoring-points",
                        {"name": name, "prepaid_enabled": False},
                    )
                )
        invite = api("POST", f"properties/{prop['id']}/join-codes", {})
        request = api("POST", "join-requests", {"code": invite["code"]}, "tenant")
        lease = api(
            "POST",
            f"join-requests/{request['id']}/approve",
            {
                "monitoring_point_ids": [
                    point["id"],
                    *([control_point["id"]] if control_point else []),
                    *[row["id"] for row in analysis_points],
                ]
            },
        )
        repository = FirestoreManagementRepository(Settings(_env_file=None))
        management = ManagementService(repository)
        owner = Principal(private["owner"]["uid"], Role.OWNER)
        if args.analysis:
            from analysis_support import seed_history

            from eazy.analysis.synthetic import daily_values

            fixture_time = datetime.now(UTC)
            fixture_management = ManagementService(
                repository, clock=lambda: fixture_time - timedelta(days=100)
            )
            for index, row in enumerate(analysis_points):
                synthetic_device = fixture_management.provision_local_device(
                    owner, "SYNTHETIC HISTORY FIXTURE — not actual hardware", uuid4().hex
                )
                bound = fixture_management.bind_device(
                    owner, row["id"], synthetic_device["id"], row["version"]
                )
                values = daily_values()
                if index == 1:
                    values[50] = 30.0
                seed_history(repository, bound, values, now=fixture_time)
            (OUT / "analysis-fixture-provenance.json").write_text(
                json.dumps(
                    {
                        "source": "CONTROLLED_SYNTHETIC_OPERATOR_AGGREGATES",
                        "days_per_point": 70,
                        "points": 2,
                        "fixture_binding_date_is_artificial": True,
                        "actual_hardware_history": False,
                        "seventy_day_simulator_ingestion_claimed": False,
                        "app_sdk_and_api_are_genuine": True,
                    },
                    indent=2,
                )
                + "\n"
            )
        device = management.provision_local_device(
            owner, "SYNTHETIC TEST HTTPS device", uuid4().hex
        )
        point = api(
            "POST",
            f"monitoring-points/{point['id']}/device-bindings",
            {"device_id": device["id"], "expected_version": 1},
        )
        token = issue(
            management,
            owner,
            device["id"],
            point["active_binding_id"],
            point["active_binding_id"],
            synthetic=True,
        )
        before = financial_fingerprint(repository)
        cert, key = write_test_certificate(OUT)
        os.chmod(key, 0o600)
        settings = Settings(_env_file=None, EAZY_DEVICE_TELEMETRY_ENABLED=True)
        start(None, 18443, server_config(settings, PEER, 18443, frozenset({PEER}), cert, key))
        queue = capture(point["active_binding_id"], point["active_binding_id"], 5, 1)
        save(OUT / "synthetic-client-queue.json", queue)
        trust = ssl.create_default_context(cafile=str(cert))
        trust.minimum_version = ssl.TLSVersion.TLSv1_2
        with httpx.Client(verify=trust, timeout=20, follow_redirects=False) as client:
            began = time.monotonic()
            ack = send(queue, "https://127.0.0.1:18443", token, client)
            duration = time.monotonic() - began
            assert [a.quality for a in ack.acks] == [
                "STATUS_RECORDED",
                "ACCEPTED",
                "ACCEPTED",
                "ACCEPTED",
                "STATUS_RECORDED",
            ]
            duplicate = send(ack, "https://127.0.0.1:18443", token, client, replay=True)
            assert all(a.quality == "DUPLICATE" for a in duplicate.acks)
        save(OUT / "synthetic-client-queue.json", duplicate)
        view = api("GET", f"monitoring-points/{point['id']}/live")
        assert view["data_origin"] == "SYNTHETIC_TEST" and view["latest"]["sequence"] == 3
        assert (
            view["latest_event"]["sensor_status"] == "NO_DATA" and view["billing_eligible"] is False
        )
        resources = {
            "property_id": prop["id"],
            "point_id": point["id"],
            "hidden_point_id": hidden["id"],
            "tenancy_id": lease["id"],
            **({"control_point_id": control_point["id"]} if control_point else {}),
            **(
                {
                    "analysis_point_id": analysis_points[0]["id"],
                    "anomaly_point_id": analysis_points[1]["id"],
                }
                if analysis_points
                else {}
            ),
        }
        (OUT / "pilot-resources.json").write_text(json.dumps(resources, indent=2) + "\n")
        evidence = {
            "actual_verified_TLS": True,
            "client_upload_seconds": duration,
            "initial_acks": [a.quality for a in ack.acks],
            "replay_acks": [a.quality for a in duplicate.acks],
            "projection_status": duplicate.projection_status,
            "financial_state_unchanged": financial_fingerprint(repository) == before,
        }
        assert evidence["financial_state_unchanged"]
        (OUT / "pilot-api-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n")
        if args.control_demo:
            from eazy.domain import AppError

            demonstrations = normal_app.state.control_demonstrations
            original_snapshot = demonstrations.snapshot
            injected = {"post_demo_effect_response_loss": False, "real_financial_posting": False}

            def snapshot(actor, key, entry, outcome=None):
                result = original_snapshot(actor, key, entry, outcome)
                if (
                    outcome == "SIMULATED_TOP_UP_RECORDED"
                    and actor.role == Role.TENANT
                    and not injected["post_demo_effect_response_loss"]
                ):
                    injected["post_demo_effect_response_loss"] = True
                    (OUT / "injected-demo-loss.json").write_text(
                        json.dumps(injected, indent=2) + "\n"
                    )
                    raise AppError(
                        "INJECTED_DEMO_RESPONSE_LOSS",
                        "Injected failure after synthetic-only effect.",
                        503,
                        True,
                    )
                return result

            demonstrations.snapshot = snapshot
        browser_python = str(args.browser_python)
        journey = (
            "analysis_browser_journey.py"
            if args.analysis
            else "control_demo_browser_journey.py"
            if args.control_demo
            else "telemetry_browser_journey.py"
        )
        browser_command = [browser_python, str(ROOT / "backend/tools" / journey)]
        result = subprocess.run(
            browser_command, cwd=ROOT, timeout=450 if args.analysis else 300, check=False
        )
        assert financial_fingerprint(repository) == before
        return result.returncode
    finally:
        if static:
            static.shutdown()
            static.server_close()
        for server in reversed(servers):
            server.should_exit = True
        for thread in reversed(threads):
            thread.join(timeout=15)
        if repository:
            repository.close()


if __name__ == "__main__":
    raise SystemExit(main())
