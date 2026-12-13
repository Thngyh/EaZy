"""Bounded genuine Web acceptance with owned demo-only services and verifier."""

import argparse
import functools
import json
import os
import secrets
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests
import uvicorn

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", required=True, type=Path)
    parser.add_argument("--browser-python")
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Keep only owned loopback Local demo services until Ctrl-C",
    )
    parser.add_argument("--serve-seconds", type=int, default=0)
    args = parser.parse_args()
    if (not args.serve and not args.browser_python) or not 0 <= args.serve_seconds <= 3600:
        parser.error("Supply --browser-python for acceptance, or --serve for local inspection")
    out = args.evidence_dir.resolve()
    if not out.is_relative_to(Path("/tmp")) or out.exists():
        parser.error("Use a fresh private temporary evidence directory")
    out.mkdir(mode=0o700)
    from eazy.accounts.emulator import create_local_api, create_local_worker
    from eazy.config import Settings

    config = Settings(_env_file=None)
    if config.project_id != "demo-eazy-local" or not config.use_emulators or config.is_staging:
        raise ValueError("Demo emulator isolation required")
    from scripts.emulator_session import check_available

    for port in [8145, 18000, 18002]:
        check_available(port)
    os.environ.update(
        {
            "EAZY_WEB_EVIDENCE_DIR": str(out),
            "EAZY_TEST_PYTHON": sys.executable,
            "EAZY_ONBOARDING_LOCAL_CALLER_TOKEN": secrets.token_urlsafe(32),
            "EAZY_ONBOARDING_LOCAL_WORKER_URL": "http://127.0.0.1:18002",
            "EAZY_ONBOARDING_REGISTRATION_EPOCH": str(int(time.time()) - 1),
            "EAZY_WEB_ORIGINS": "http://localhost:8145,http://127.0.0.1:8145",
            "EAZY_FINANCIAL_SIMULATION": "true",
            "EAZY_CONTROL_DEMO_ENABLED": "true",
            "EAZY_ANALYSIS_ENABLED": "true",
        }
    )
    servers, threads = [], []
    verifier_child, static, api = None, None, None

    def start(app, port):
        server = uvicorn.Server(
            uvicorn.Config(
                app,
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
            if time.monotonic() > deadline or not thread.is_alive():
                raise RuntimeError("Owned service startup failed")
            time.sleep(0.05)

    class Files(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    try:
        # The verifier is a separate synthetic identity. Its role also passes
        # through the independent serialized onboarding writer, never ad-hoc claims.
        auth_url = "http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1/accounts:"
        verifier_email = "independent-verifier@eazy.test"
        verifier_password = secrets.token_urlsafe(32)

        def auth_call(action, body):
            response = requests.post(auth_url + action + "?key=demo-key", json=body, timeout=10)
            if response.status_code != 200:
                raise RuntimeError(
                    "Synthetic verifier Auth operation failed; private body suppressed"
                )
            return response.json()

        verifier = auth_call(
            "signUp",
            {"email": verifier_email, "password": verifier_password, "returnSecureToken": True},
        )
        os.environ["EAZY_TEST_VERIFIER_UIDS"] = verifier["localId"]
        start(create_local_worker(), 18002)
        api = create_local_api()
        start(api, 18000)
        intent = {
            "username": "Independent Demo Verifier",
            "phone": None,
            "role": "OWNER",
            "acknowledged": True,
            "legal_version": "draft-2026-11-24",
        }

        def account(action):
            response = requests.post(
                "http://127.0.0.1:18000/api/v1/account/" + action,
                headers={"Authorization": "Bearer " + verifier["idToken"]},
                json=intent,
                timeout=15,
            )
            if response.status_code != 200:
                raise RuntimeError(
                    "Synthetic verifier account setup failed: HTTP " + str(response.status_code)
                )
            return response.json()

        assert account("registration-draft")["registration_intent_confirmed"]
        auth_call("sendOobCode", {"requestType": "VERIFY_EMAIL", "idToken": verifier["idToken"]})
        mail = requests.get(
            "http://127.0.0.1:9099/emulator/v1/projects/demo-eazy-local/oobCodes", timeout=5
        ).json()
        code = next(
            row["oobCode"]
            for row in mail["oobCodes"]
            if row["email"] == verifier_email and row["requestType"] == "VERIFY_EMAIL"
        )
        auth_call("update", {"oobCode": code})
        verifier = auth_call(
            "signInWithPassword",
            {"email": verifier_email, "password": verifier_password, "returnSecureToken": True},
        )
        assert account("onboarding")["role"] == "OWNER"
        verifier = auth_call(
            "signInWithPassword",
            {"email": verifier_email, "password": verifier_password, "returnSecureToken": True},
        )
        token = out / "private-verifier-token"
        token.write_text(verifier["idToken"])
        token.chmod(0o600)
        web = ROOT / "apps/flutter/build/v2-local"
        if not (web / "main.dart.js").is_file():
            raise ValueError("Build the actual normal main.dart first")
        static = ThreadingHTTPServer(
            ("127.0.0.1", 8145), functools.partial(Files, directory=str(web))
        )
        threads.append(threading.Thread(target=static.serve_forever, daemon=True))
        threads[-1].start()
        with (out / "private-worker.log").open("x") as log:
            verifier_child = subprocess.Popen(
                [
                    sys.executable,
                    str(ROOT / "backend/tools/v2_demo_worker.py"),
                    "--verifier-token-file",
                    str(token),
                ],
                cwd=ROOT,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            if args.serve:
                print(
                    "Owned Local demo: http://127.0.0.1:8145; API18000; onboarding18002. "
                    "No cloud or physical control.",
                    flush=True,
                )
                started = time.monotonic()
                while not args.serve_seconds or time.monotonic() - started < args.serve_seconds:
                    if verifier_child.poll() is not None:
                        raise RuntimeError(
                            "Independent verifier stopped; review private worker log"
                        )
                    time.sleep(1)
                return 0
            result = subprocess.run(
                [args.browser_python, str(ROOT / "backend/tools/v2_browser_journey.py")],
                cwd=ROOT,
                timeout=540,
                check=False,
            )
        repo = api.state.management_repository
        collections = [
            "properties",
            "monitoringPoints",
            "tenancies",
            "wallets",
            "walletOperations",
            "ledgerTransactions",
            "billingPeriods",
            "notificationIntents",
            "accountClaimLocks",
        ]
        rows = {
            name: [s.to_dict() for s in repo.client.collection(name).stream()]
            for name in collections
        }
        ledger = rows["ledgerTransactions"]
        state = {
            "captured_before_cleanup": True,
            "browser_exit": result.returncode,
            "worker_exit_before_cleanup": verifier_child.poll(),
            "collection_counts": {k: len(v) for k, v in rows.items()},
            "ledger_balanced": all(
                sum(e["delta_sen"] for e in row["entries"]) == 0 for row in ledger
            ),
            "unique_transaction_ids": len({r["id"] for r in ledger}) == len(ledger),
            "wallets_reconciled": all(
                sum(
                    e["delta_sen"]
                    for row in ledger
                    for e in row["entries"]
                    if e["account"] == "wallet:" + wallet["id"]
                )
                == wallet["available_sen"]
                for wallet in rows["wallets"]
            ),
            "exact_expected_demo_postings": len(ledger) == 3
            and sorted(w["available_sen"] for w in rows["wallets"]) == [800, 2200],
            "wallets": [
                {"type": w["wallet_type"], "balance_sen": w["available_sen"]}
                for w in rows["wallets"]
            ],
            "independent_posting_actor": all(
                r["posting_actor_uid"] == verifier["localId"]
                for r in ledger
                if r["transaction_type"] == "topup"
            ),
            "all_claim_locks_released": all(
                r["state"] == "released" for r in rows["accountClaimLocks"]
            ),
        }
        (out / "precleanup-state.json").write_text(json.dumps(state, indent=2) + "\n")
        assert (
            state["ledger_balanced"]
            and state["wallets_reconciled"]
            and (result.returncode != 0 or state["exact_expected_demo_postings"])
            and state["unique_transaction_ids"]
            and state["independent_posting_actor"]
        )
        return result.returncode
    finally:
        if verifier_child and verifier_child.poll() is None:
            verifier_child.terminate()
            verifier_child.wait(timeout=10)
        if static:
            static.shutdown()
            static.server_close()
        for s in reversed(servers):
            s.should_exit = True
        for t in reversed(threads):
            t.join(timeout=10)


if __name__ == "__main__":
    raise SystemExit(main())
