"""Owned local services/fixtures for one bounded genuine browser acceptance run."""

import argparse
import functools
import json
import os
import secrets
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
    parser.add_argument(
        "--prepaid-presentation",
        action="store_true",
        help="Test fixed credit/message fixtures and unchanged account journeys",
    )
    parser.add_argument(
        "--journey",
        choices=["telemetry", "control", "analysis", "accounts"],
        help="Choose an existing genuine browser journey with the same explicit Local services",
    )
    parser.add_argument(
        "--serve", action="store_true", help="Keep owned loopback demo services until Ctrl-C"
    )
    parser.add_argument(
        "--serve-seconds", type=int, default=0, help="Optional bounded serve smoke duration"
    )
    args = parser.parse_args()
    if not 0 <= args.serve_seconds <= 3600 or (args.serve_seconds and not args.serve):
        parser.error("Use --serve with a bounded0–3600 second duration, or0 for Ctrl-C")
    if args.prepaid_presentation and not (args.analysis and args.control_demo):
        parser.error("Presentation acceptance requires explicit --analysis and --control-demo")
    if args.journey == "control" and not args.control_demo:
        parser.error("Control journey requires --control-demo")
    if args.journey == "analysis" and not args.analysis:
        parser.error("Analysis journey requires --analysis")
    if args.journey == "accounts" and not args.prepaid_presentation:
        parser.error("Account/presentation journey requires --prepaid-presentation")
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
    os.environ["EAZY_TEST_PYTHON"] = sys.executable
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
        from scripts.emulator_session import check_available

        check_available(port)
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
        if args.prepaid_presentation:
            from backend.tools.prepaid_demo_templates import seed_templates

            assert control_point is not None
            key = control_point["id"]
            started = api(
                "POST",
                f"monitoring-points/{key}/demonstrations/control",
                {
                    "scenario": "POSITIVE_CREDIT",
                    "operation_key": uuid4().hex,
                    "confirmed": True,
                },
            )
            demos = normal_app.state.control_demonstrations
            with demos.lock:
                entry = demos.current(owner, key)
                initial = entry.model.view(owner)
                # Trusted fixed input, not usage-to-cost calculation or a debit.
                entry.model.fixture_inputs(
                    credit_sen=8500, transfer_evaluated=False, safety_locked=False, online=False
                )
                final = entry.model.view(owner)
            assert started["fixture_available_sen"] == initial["fixture_available_sen"] == 10000
            assert final["fixture_available_sen"] == 8500 and final["credit_percent"] is None
            assert final["physically_confirmed_supply"] == "UNKNOWN"
            template_counts = []
            for actor in [owner, Principal(private["tenant"]["uid"], Role.TENANT)]:
                made = seed_templates(Settings(_env_file=None), repository, actor, key)
                template_counts.append(len(made["created"]))
            assert template_counts == [2, 2]
            (OUT / "prepaid-fixture-provenance.json").write_text(
                json.dumps(
                    {
                        "classification": "FIXED_OPERATOR_SCENARIO_NOT_STAGE5B_CONSUMPTION",
                        "fictional_credit_inputs_sen": [10000, 8500],
                        "derived_from_kwh_or_pricing": False,
                        "credit_percent": None,
                        "reference_cycle": "UNAPPROVED_NOT_EVALUATED",
                        "template_labels": [30, 10],
                        "automated_threshold_evaluated": False,
                        "financial_state_unchanged": financial_fingerprint(repository) == before,
                    },
                    indent=2,
                )
                + "\n"
            )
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
        if args.serve:
            ready = {
                "status": "READY_LOCAL_SYNTHETIC_ONLY",
                "web": "http://127.0.0.1:8145",
                "api": "http://127.0.0.1:18000/api/v1",
                "pid": os.getpid(),
                "accounts": "demo/private-synthetic-logins.json (private, never commit)",
                "public_preview": False,
                "finance_or_physical_control": False,
            }
            (OUT / "serve-ready.json").write_text(json.dumps(ready, indent=2) + "\n")
            assert api("GET", "health")["firebase_mode"] == "emulators"
            print(
                "READY: owned loopback synthetic demo at http://127.0.0.1:8145; Ctrl-C stops it.",
                flush=True,
            )
            deadline = time.monotonic() + args.serve_seconds if args.serve_seconds else None
            try:
                while deadline is None or time.monotonic() < deadline:
                    if any(not thread.is_alive() for thread in threads):
                        raise RuntimeError("Owned demo service stopped unexpectedly")
                    time.sleep(0.2)
            except KeyboardInterrupt:
                pass
            assert financial_fingerprint(repository) == before
            return 0
        browser_python = str(args.browser_python)
        journey = (
            "prepaid_account_browser_journey.py"
            if args.prepaid_presentation
            else "analysis_browser_journey.py"
            if args.analysis
            else "control_demo_browser_journey.py"
            if args.control_demo
            else "telemetry_browser_journey.py"
        )
        if args.journey:
            journey = {
                "telemetry": "telemetry_browser_journey.py",
                "control": "control_demo_browser_journey.py",
                "analysis": "analysis_browser_journey.py",
                "accounts": "prepaid_account_browser_journey.py",
            }[args.journey]
        browser_command = [browser_python, str(ROOT / "backend/tools" / journey)]
        result = subprocess.run(
            browser_command,
            cwd=ROOT,
            timeout=600 if args.prepaid_presentation else 450 if args.analysis else 300,
            check=False,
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
