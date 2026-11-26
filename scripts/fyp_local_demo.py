"""Reproducible synthetic FYP workflow using existing emulators/API/simulator.

Start Auth/Firestore/RTDB and `python -m eazy.accounts.local` first.
No cloud credentials, synthetic-user cleanup or financial capabilities are used.
Private login output stays exclusively in an explicitly requested /tmp directory.
"""

import argparse
import json
import os
import secrets
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

import httpx
from eazy.config import Settings
from eazy.domain import Principal, Role
from eazy.management.firestore import FirestoreManagementRepository
from eazy.management.service import ManagementService
from eazy.pricing.service import PricingService

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", required=True)
    parser.add_argument("--api-port", type=int, default=8100)
    args = parser.parse_args()
    out = Path(args.evidence_dir).resolve()
    if not out.is_relative_to(Path("/tmp")):
        raise RuntimeError(
            "Synthetic identities/evidence must stay in a /tmp directory"
        )
    out.mkdir(parents=True, exist_ok=True)
    config = Settings(_env_file=None)
    if (
        config.is_staging
        or not config.use_emulators
        or config.project_id != "demo-eazy-local"
        or config.financial_simulation
        or config.device_telemetry_enabled
        or "GOOGLE_APPLICATION_CREDENTIALS" in os.environ
    ):
        raise RuntimeError(
            "Only emulator-only demo with finance/ingress disabled is permitted"
        )
    auth = f"http://{config.local_hosts[0]}"
    api = f"http://127.0.0.1:{args.api_port}/api/v1"
    evidence = []
    private = {}
    with httpx.Client(timeout=30, follow_redirects=False) as client:
        health = client.get(api + "/health").json()
        assert (
            health["project_id"] == config.project_id
            and health["firebase_mode"] == "emulators"
        )

        def auth_call(action, body):
            r = client.post(
                auth + "/identitytoolkit.googleapis.com/v1/accounts:" + action,
                params={"key": "demo-api-key"},
                json=body,
            )
            assert r.status_code == 200, (
                "Synthetic Auth operation failed; private body suppressed"
            )
            return r.json()

        def request(
            method, path, body=None, actor="owner", expected=(200, 201), query=None
        ):
            r = client.request(
                method,
                api + "/" + path,
                headers={"Authorization": "Bearer " + private[actor]["token"]},
                json=body,
                params=query,
            )
            assert r.status_code in expected, f"{method} {path}: HTTP {r.status_code}"
            return r.json()

        for label, role in [
            ("owner", "OWNER"),
            ("tenant", "TENANT"),
            ("outsider", "TENANT"),
        ]:
            email, password = (
                f"fyp-{label}-{uuid4().hex}@eazy.test",
                secrets.token_urlsafe(24) + "9aA!",
            )
            signed = auth_call(
                "signUp",
                {"email": email, "password": password, "returnSecureToken": True},
            )
            private[label] = {
                "email": email,
                "password": password,
                "token": signed["idToken"],
                "uid": signed["localId"],
            }
            intent = {
                "username": "FYP " + label.title(),
                "role": role,
                "phone": None,
                "acknowledged": True,
                "legal_version": "draft-2026-11-24",
            }
            draft = request("POST", "account/registration-draft", intent, label)
            assert draft["registration_intent_confirmed"] and draft["role"] is None
            auth_call(
                "sendOobCode",
                {"requestType": "VERIFY_EMAIL", "idToken": signed["idToken"]},
            )
            oob = client.get(
                auth + "/emulator/v1/projects/demo-eazy-local/oobCodes"
            ).json()
            code = next(
                c["oobCode"]
                for c in oob["oobCodes"]
                if c["email"] == email and c["requestType"] == "VERIFY_EMAIL"
            )
            auth_call("update", {"oobCode": code})
            private[label]["token"] = auth_call(
                "signInWithPassword",
                {"email": email, "password": password, "returnSecureToken": True},
            )["idToken"]
            onboarded = request("POST", "account/onboarding", intent, label)
            assert onboarded["role"] == role
            private[label]["token"] = auth_call(
                "signInWithPassword",
                {"email": email, "password": password, "returnSecureToken": True},
            )["idToken"]
            assert request("GET", "me", actor=label)["role"] == role
            evidence.append(
                {
                    "step": "fresh_registration_verification_worker_login",
                    "role": role,
                    "synthetic_uid": private[label]["uid"],
                    "result": "PASS",
                }
            )

        prop = request(
            "POST",
            "properties",
            {"name": "FYP synthetic home", "address": "Local emulator"},
        )
        unit = request("POST", f"properties/{prop['id']}/units", {"name": "Room A"})
        point = request(
            "POST",
            f"properties/{prop['id']}/monitoring-points",
            {
                "name": "Room A virtual meter",
                "unit_id": unit["id"],
                "prepaid_enabled": False,
            },
        )
        hidden = request(
            "POST",
            f"properties/{prop['id']}/monitoring-points",
            {"name": "Owner private meter"},
        )
        invite = request(
            "POST", f"properties/{prop['id']}/join-codes", {"valid_hours": 1}
        )
        join = request("POST", "join-requests", {"code": invite["code"]}, "tenant")
        for kind in ("live", "usage", "alerts", "alert-rules"):
            request(
                "GET",
                f"monitoring-points/{point['id']}/{kind}",
                actor="tenant",
                expected=(404,),
            )
        lease = request(
            "POST",
            f"join-requests/{join['id']}/approve",
            {"unit_ids": [unit["id"]], "monitoring_point_ids": [point["id"]]},
        )
        path = f"monitoring-points/{point['id']}"
        for label in ("owner", "tenant"):
            assert request("GET", path + "/live", actor=label)["latest"] is None
        request(
            "GET",
            f"monitoring-points/{hidden['id']}/live",
            actor="tenant",
            expected=(404,),
        )
        request("GET", path + "/live", actor="outsider", expected=(404,))
        request(
            "PATCH",
            path + "/alert-rules",
            {"expected_version": 0, "rules": []},
            actor="tenant",
            expected=(403,),
        )
        evidence.append(
            {"step": "property_room_explicit_approval_and_scope", "result": "PASS"}
        )

        repository = FirestoreManagementRepository(config)
        try:
            owner = Principal(private["owner"]["uid"], Role.OWNER)
            management = ManagementService(repository)
            device = management.provision_local_device(
                owner, "FYP LOCAL_TEST_ONLY virtual meter", uuid4().hex
            )
            point = request(
                "POST",
                path + "/device-bindings",
                {"device_id": device["id"], "expected_version": point["version"]},
            )
            # Explicit synthetic historical policy fixture; normal API still rejects current months.
            local = datetime.now(ZoneInfo("Asia/Kuala_Lumpur"))
            month = local.strftime("%Y-%m")
            historical = (
                local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                - timedelta(days=1)
            ).astimezone(UTC)
            rate = PricingService(repository, lambda: historical).configure(
                owner,
                point["id"],
                {
                    "mode": "CUSTOM_FIXED_RATE",
                    "effective_month": month,
                    "expected_version": 0,
                    "rate_rm_per_kwh": "0.50",
                },
            )
            request(
                "PATCH",
                path + "/alert-rules",
                {
                    "expected_version": 0,
                    "rules": [
                        {
                            "kind": kind,
                            "threshold": threshold,
                            "duration_seconds": 20,
                            "cooldown_seconds": 30,
                            "enabled": True,
                        }
                        for kind, threshold in [
                            ("HIGH_POWER", "500"),
                            ("POWER_INCREASE", "300"),
                            ("SUSTAINED_HIGH", "500"),
                            ("STALE_REPORTING", "120"),
                        ]
                    ],
                },
            )
            financial = (
                "wallets",
                "walletOperations",
                "ledgerTransactions",
                "walletTransactions",
                "financialDecisions",
                "financialAuditEvents",
            )
            before = repository.run(
                lambda tx: {c: tx.find(c, {}, limit=1000) for c in financial}
            )
            cli = [
                sys.executable,
                "-m",
                "simulator.run",
                "--owner-uid",
                private["owner"]["uid"],
                "--point-id",
                point["id"],
                "--scenario",
                "increasing",
                "--interval-seconds",
                "10",
                "--count",
                "7",
                "--evaluate-alerts",
            ]
            r = subprocess.run(
                cli, cwd=ROOT, capture_output=True, text=True, timeout=90, check=False
            )
            (out / "simulator-increasing.log").write_text(r.stdout + r.stderr)
            assert r.returncode == 0, (
                "Existing simulator failed; see sanitized simulator log"
            )
            outputs = [
                json.loads(line)
                for line in r.stdout.splitlines()
                if line.startswith("{")
            ]
            rows = [row for row in outputs if "quality" in row]
            assert len(rows) == 7 and all(row["quality"] == "ACCEPTED" for row in rows)
            for label in ("owner", "tenant"):
                live = request("GET", path + "/live", actor=label)
                assert live["latest"]["provenance"] == "LOCAL_SIMULATOR"
                assert live["latest"]["power_w"] == "2520.000000000"
                for interval in ("hour", "day", "month"):
                    usage = request(
                        "GET",
                        path + "/usage",
                        actor=label,
                        query={"interval": interval},
                    )
                    assert (
                        usage["items"]
                        and usage["empty_intervals"] == "UNKNOWN_NOT_ZERO"
                    )
                preview = request("GET", path + "/billing/preview", actor=label)
                assert preview["calculation_availability"] == "AVAILABLE"
                assert (
                    preview["rate_version_id"] == rate["id"] and preview["non_posting"]
                )
                assert preview["observed_kwh"] == "0.027000000"
                assert (
                    preview["rounded_preview_sen"] == 1
                )  # Synthetic RM0.0135 rounds to one sen.
            detected = {
                "created": [
                    event
                    for output in outputs
                    for event in output.get("rule_evaluation", {}).get("created", [])
                ]
            }
            assert {event["rule"] for event in detected["created"]} == {
                "HIGH_POWER",
                "POWER_INCREASE",
                "SUSTAINED_HIGH",
            }
            assert request("POST", path + "/alerts/evaluate", {})["created"] == []
            history = request("GET", path + "/alerts", actor="tenant")
            assert len(history["items"]) == len(detected["created"])
            after = repository.run(
                lambda tx: {c: tx.find(c, {}, limit=1000) for c in financial}
            )
            assert before == after
            evidence.append(
                {
                    "step": "original_simulator_to_both_roles_cost_and_alerts",
                    "result": "PASS",
                    "observed_kwh": preview["observed_kwh"],
                    "unrounded_cost_rm": preview["unrounded_cost_rm"],
                    "rounded_preview_sen": preview["rounded_preview_sen"],
                    "detections": [e["rule"] for e in detected["created"]],
                    "financial_collections_unchanged": True,
                    "rate_fixture_clock": historical.isoformat(),
                    "rate_version_id": rate["id"],
                }
            )
            # Keep the approved tenancy active for manual/browser inspection. Revocation is
            # covered by permanent unit/emulator tests; -- no real user deletion or cloud writes.
            private["resources"] = {
                "property_id": prop["id"],
                "unit_id": unit["id"],
                "point_id": point["id"],
                "hidden_point_id": hidden["id"],
                "tenancy_id": lease["id"],
                "device_id": device["id"],
            }
            private_path = out / "private-synthetic-logins.json"
            fd = os.open(private_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                json.dump(private, f)
            (out / "demo-results.json").write_text(
                json.dumps(
                    {
                        "assessment": "PASS",
                        "project": config.project_id,
                        "cloud_writes": False,
                        "base_head": "3d4cf1c1ec9489032a1359088b42eec8ab4a0e6d",
                        "source_state": "local uncommitted patch",
                        "resources": private["resources"],
                        "steps": evidence,
                    },
                    indent=2,
                )
                + "\n"
            )
            print(
                json.dumps(
                    {
                        "assessment": "PASS",
                        "steps": len(evidence),
                        "results": str(out / "demo-results.json"),
                    }
                )
            )
        finally:
            repository.close()


if __name__ == "__main__":
    main()
