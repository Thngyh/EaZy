"""Owned Local acceptance harness for the existing application, never a demo app.

Use only inside scripts/emulator_session.py. Financial simulation must be explicitly
requested and is enabled AFTER the unchanged non-posting telemetry seed completes.
Only disposable demo identities and approved manual simulated funding are used.
"""

import argparse
import functools
import json
import os
import secrets
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--browser-python", type=Path, required=True)
    parser.add_argument("--wallet-simulation", action="store_true")
    parser.add_argument("--journey", choices=["core", "reports", "uiux"], default="core")
    args = parser.parse_args()
    out = args.evidence_dir.resolve()
    if not out.is_relative_to(Path(tempfile.gettempdir()).resolve()) or out.exists():
        parser.error("Use a fresh private temporary evidence directory")
    if args.journey == "core" and not args.wallet_simulation:
        parser.error("Explicit --wallet-simulation is required for approved core acceptance")
    if args.journey != "core" and args.wallet_simulation:
        parser.error("Read-only acceptance must retain the non-posting finance-disabled profile")
    from eazy.accounts.emulator import create_local_api, create_local_worker
    from eazy.config import Settings
    from eazy.domain import Principal, Role
    from eazy.management.service import ManagementService

    config = Settings(_env_file=None)
    config.validate_profile()
    if (
        config.environment not in {"development", "test"}
        or config.project_id != "demo-eazy-local"
        or not config.use_emulators
        or config.financial_simulation
        or config.device_telemetry_enabled
    ):
        parser.error("Owned demo emulators with finance/ingress initially disabled required")
    web = ROOT / "apps/flutter/build/fyp2-analysis"
    if not (web / "main.dart.js").is_file():
        parser.error("Build the real normal Flutter entrypoint first")
    from scripts.emulator_session import check_available

    for port in [8145, 18000, 18002]:
        check_available(port)  # Shared platform-safe TIME_WAIT/exclusive-listener check.
    out.mkdir(mode=0o700)
    os.environ["EAZY_WEB_EVIDENCE_DIR"] = str(out)
    os.environ["EAZY_TEST_PYTHON"] = sys.executable
    os.environ["EAZY_ONBOARDING_LOCAL_CALLER_TOKEN"] = secrets.token_urlsafe(32)
    os.environ["EAZY_ONBOARDING_LOCAL_WORKER_URL"] = "http://127.0.0.1:18002"
    os.environ["EAZY_ONBOARDING_REGISTRATION_EPOCH"] = str(int(time.time()) - 1)
    os.environ["EAZY_WEB_ORIGINS"] = "http://localhost:8145,http://127.0.0.1:8145"
    servers, threads = [], []
    static = None
    app = None

    class QuietFiles(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    def start(application, port):
        server = uvicorn.Server(
            uvicorn.Config(
                application,
                host="127.0.0.1",
                port=port,
                access_log=False,
                log_config=None,
                proxy_headers=False,
                ws="none",
            )
        )
        servers.append(server)
        thread = threading.Thread(target=server.run, daemon=True)
        threads.append(thread)
        thread.start()
        deadline = time.monotonic() + 20
        while not server.started:
            if not thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("Owned Local API startup failed")
            time.sleep(0.05)

    try:
        start(create_local_worker(), 18002)
        app = create_local_api()
        start(app, 18000)
        static = ThreadingHTTPServer(
            ("127.0.0.1", 8145), functools.partial(QuietFiles, directory=str(web))
        )
        thread = threading.Thread(target=static.serve_forever, daemon=True)
        thread.start()
        command = [
            sys.executable,
            str(ROOT / "scripts/fyp_local_demo.py"),
            "--evidence-dir",
            str(out / "demo"),
            "--api-port",
            "18000",
        ]
        with (out / "seed-private.log").open("x") as log:
            seeded = subprocess.run(
                command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=120
            )
        if seeded.returncode:
            raise RuntimeError("Original non-posting seed failed; inspect private log")
        private = json.loads((out / "demo/private-synthetic-logins.json").read_text())
        if args.journey == "reports":
            # The original report journey asserts the original simulator's
            # quarantined point. Run that unchanged setup, not a fabricated API.
            with (out / "simulator-private.log").open("x") as log:
                scenarios = subprocess.run(
                    [sys.executable, str(ROOT / "scripts/fyp_simulator_validation.py")],
                    cwd=ROOT,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=300,
                )
            if scenarios.returncode:
                raise RuntimeError("Original quality simulator scenarios failed")
        settings = config
        if args.journey == "core":
            settings = Settings(
                _env_file=None,
                EAZY_FINANCIAL_SIMULATION=True,
                EAZY_TEST_VERIFIER_UIDS=private["owner"]["uid"],
            )
            settings.validate_profile()
            app.state.settings = settings
            actor = Principal(private["owner"]["uid"], Role.OWNER)
            ManagementService(app.state.management_repository).provision_local_device(
                actor, "Unassigned software acceptance device", secrets.token_hex(16)
            )
        from backend.tools.concurrency_evidence import financial_fingerprint

        before = financial_fingerprint(app.state.management_repository)
        os.environ["EAZY_BROWSER_API_URL"] = "http://localhost:18000/api/v1"
        child = (
            ROOT
            / {
                "core": "backend/tools/software_browser_journey.py",
                "reports": "scripts/fyp_web_acceptance.py",
                "uiux": "backend/tools/uiux_browser_journey.py",
            }[args.journey]
        )
        (out / "test-scope.json").write_text(
            json.dumps(
                {
                    "project": settings.project_id,
                    "simulation": "EXPLICIT LOCAL APPROVED MANUAL WALLET FUNDING ONLY"
                    if args.journey == "core"
                    else "FINANCE DISABLED / READ-ONLY UI ACCEPTANCE",
                    "journey": args.journey,
                    "pilot_billing_eligible": False,
                    "production_application_entrypoint": "lib/main.dart",
                    "hardware_or_cloud_operation": False,
                },
                indent=2,
            )
            + "\n"
        )
        try:
            result = subprocess.run(
                [str(args.browser_python), str(child)],
                cwd=ROOT,
                timeout=600,
                check=False,
            )
        except subprocess.TimeoutExpired:
            # subprocess.run has killed/reaped the owned child; retain pre-cleanup state.
            result = subprocess.CompletedProcess(["owned_browser"], 124)
        # Capture sanitized actual state while Auth/Firestore/owned services still exist.
        from backend.tools.concurrency_evidence import digest, wallet_state

        repository = app.state.management_repository
        wallet = wallet_state(repository, private["tenant"]["uid"])
        financial = financial_fingerprint(repository)
        bindings = [
            snapshot.to_dict()
            for snapshot in repository.client.collection("deviceBindings").stream()
        ]
        active_per_device = Counter(
            row["device_id"] for row in bindings if row["status"] == "ACTIVE"
        )
        state = {
            "active_binding_uniqueness": all(count == 1 for count in active_per_device.values()),
            "captured_before_owned_service_cleanup": True,
            "browser_exit": result.returncode,
            "wallet": wallet,
            "financial": financial,
            "binding_records": [
                {
                    "id_digest": digest(row["id"]),
                    "device_digest": digest(row["device_id"]),
                    "status": row["status"],
                    "epoch_digest": digest(row["energy_epoch"]),
                }
                for row in bindings
            ],
            "approved_manual_wallet_mode": args.journey == "core",
            "financial_state_unchanged": financial == before,
        }
        (out / "precleanup-state.json").write_text(json.dumps(state, indent=2) + "\n")
        if result.returncode == 0:
            assert state["active_binding_uniqueness"]
            assert all(
                wallet[key]
                for key in ("balanced", "reconciled", "no_duplicate_posting", "nonnegative")
            )
            if args.journey == "core":
                assert financial["ledgerTransactions"]["count"] == 1
                assert wallet["wallets"] == [{"type": "personal", "balance_sen": 10000}]
            else:
                assert financial == before
        return result.returncode
    finally:
        if static:
            static.shutdown()
            static.server_close()
        for server in reversed(servers):
            server.should_exit = True
        for thread in reversed(threads):
            thread.join(timeout=10)
        if any(thread.is_alive() for thread in threads):
            raise RuntimeError("Owned Local service did not stop")


if __name__ == "__main__":
    raise SystemExit(main())
