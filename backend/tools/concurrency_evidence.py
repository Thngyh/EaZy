"""Bounded, real-emulator observations; no injected faults or changed retries.

Run inside scripts/emulator_session.py. Each revision runs in a fresh Python
process with its own source path. Writes only disposable emulator fixtures and
sanitized evidence; captures Auth/Firestore state before fixture teardown.
"""

from __future__ import annotations

import argparse
import contextvars
import functools
import hashlib
import importlib
import json
import os
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from uuid import uuid4

TAG = contextvars.ContextVar("fyp_concurrency_request", default="setup")
OPERATION = contextvars.ContextVar("fyp_concurrency_operation", default="outside")
MONEY_COLLECTIONS = (
    "wallets",
    "walletOperations",
    "ledgerTransactions",
    "walletTransactions",
    "financialDecisions",
    "financialAuditEvents",
)


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def fetch(client: Any, collection: str, field: str, value: str) -> list[dict]:
    from google.cloud.firestore_v1.base_query import FieldFilter

    return [
        s.to_dict()
        for s in client.collection(collection)
        .where(filter=FieldFilter(field, "==", value))
        .limit(1000)
        .stream()
    ]


class Observer:
    """Only observe the genuine SDK and UoW. Never replace their result/exception."""

    def __init__(self, unit_type: Any, repo_type: Any):
        from google.cloud.firestore_v1.transaction import Transaction

        self.lock = threading.Lock()
        self.events: list[dict] = []
        self.originals: list[tuple[Any, str, Any]] = []
        self.sequence = 0
        original_run = repo_type.run

        @functools.wraps(original_run)
        def run(repository: Any, operation: Any) -> Any:
            with self.lock:
                self.sequence += 1
                label = f"operation-{self.sequence}"
            token = OPERATION.set(label)
            try:
                return original_run(repository, operation)
            finally:
                OPERATION.reset(token)

        self.originals.append((repo_type, "run", original_run))
        repo_type.run = run
        for cls, name, phase in [
            (Transaction, "_begin", "begin"),
            (Transaction, "_commit", "commit"),
            (Transaction, "_rollback", "rollback"),
            (unit_type, "get", "read"),
            (unit_type, "find", "query"),
            (unit_type, "flush", "flush"),
            (unit_type, "__init__", "callback"),
        ]:
            original = getattr(cls, name)

            def wrap(original: Any, phase: str) -> Any:
                @functools.wraps(original)
                def observed(*args: Any, **kwargs: Any) -> Any:
                    tag = TAG.get()
                    if tag == "setup":
                        return original(*args, **kwargs)
                    event = {
                        "request": tag,
                        "operation": OPERATION.get(),
                        "phase": phase,
                        "at": time.monotonic_ns(),
                        "outcome": "ok",
                    }
                    if phase in {"read", "query"}:
                        event["collection"] = args[1]  # Collection name only, never document data.
                    if phase in {"begin", "commit"}:
                        event["sdk_attempt_budget"] = getattr(args[0], "_max_attempts", None)
                    try:
                        return original(*args, **kwargs)
                    except BaseException as error:
                        event.update({"outcome": "error", "exception": type(error).__name__})
                        if phase in {"read", "query", "commit", "rollback", "begin"}:
                            # Type and phase suffice; exception text can include IDs/transport data.
                            event["cause"] = (
                                type(error.__cause__).__name__ if error.__cause__ else None
                            )
                        raise
                    finally:
                        with self.lock:
                            self.events.append(event)

                return observed

            self.originals.append((cls, name, original))
            setattr(cls, name, wrap(original, phase))

    def close(self) -> None:
        for cls, name, original in reversed(self.originals):
            setattr(cls, name, original)

    def summary(self) -> dict:
        return {
            "events": sorted(self.events, key=lambda e: e["at"]),
            "phase_outcomes": dict(
                Counter(f"{e['phase']}:{e.get('exception', 'ok')}" for e in self.events)
            ),
            "request_callback_counts": dict(
                Counter(e["request"] for e in self.events if e["phase"] == "callback")
            ),
            "operation_callback_counts": dict(
                Counter(e["operation"] for e in self.events if e["phase"] == "callback")
            ),
            "naturally_observed_aborts": sum(e.get("exception") == "Aborted" for e in self.events),
            "fault_injection": False,
        }


def call(client: Any, tag: str, path: str, headers: dict, body: dict) -> Any:
    token = TAG.set(tag)
    try:
        return client.post("/api/v1/" + path, headers=headers, json=body)
    finally:
        TAG.reset(token)


def pair(client: Any, requests: list[tuple[str, str, dict, dict]]) -> list[Any]:
    barrier = threading.Barrier(2)

    def send(row: tuple[str, str, dict, dict]) -> Any:
        barrier.wait(timeout=10)  # Synchronize callers; do not interfere with Firestore locks.
        return call(client, *row)

    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(send, requests))


def result(response: Any) -> dict:
    data = response.json()
    transaction = data.get("transaction_id")
    return {
        "status": response.status_code,
        "api_error": data.get("error", {}).get("code"),
        "operation_status": data.get("status"),
        "transaction_digest": digest(transaction) if transaction else None,
    }


def wallet_state(repo: Any, uid: str) -> dict:
    ledgers = fetch(repo.client, "ledgerTransactions", "initiator_uid", uid)
    operations = fetch(repo.client, "walletOperations", "requester_uid", uid)
    keys = {key for row in ledgers for key in row["wallet_ids"]}
    keys.update(row["destination_wallet_id"] for row in operations)
    keys.update(row["id"] for row in fetch(repo.client, "wallets", "user_uid", uid))
    wallets = {key: repo.client.collection("wallets").document(key).get().to_dict() for key in keys}
    histories = [
        row for key in keys for row in fetch(repo.client, "walletTransactions", "wallet_id", key)
    ]
    balanced = all(sum(e["delta_sen"] for e in row["entries"]) == 0 for row in ledgers)
    reconciled = all(
        wallet is not None
        and sum(
            e["delta_sen"]
            for row in ledgers
            for e in row["entries"]
            if e["account"] == "wallet:" + key
        )
        == wallet["available_sen"]
        for key, wallet in wallets.items()
    )
    unique = all(n == 1 for n in Counter(row["operation_id"] for row in ledgers).values())
    nonnegative = all(
        wallet is not None and wallet["available_sen"] >= 0 for wallet in wallets.values()
    )
    return {
        "balanced": balanced,
        "reconciled": reconciled,
        "no_duplicate_posting": unique,
        "nonnegative": nonnegative,
        "ledger_count": len(ledgers),
        "history_count": len(histories),
        "operations": len(operations),
        "wallets": sorted(
            [
                {"type": w["wallet_type"], "balance_sen": w["available_sen"]}
                for w in wallets.values()
                if w
            ],
            key=lambda w: w["type"],
        ),
        "ledger_digest": digest(sorted(ledgers, key=lambda r: r["id"])),
        "wallet_digest": digest(wallets),
    }


def financial_fingerprint(repo: Any) -> dict:
    rows = {}
    for name in MONEY_COLLECTIONS:
        values = [s.to_dict() for s in repo.client.collection(name).limit(10000).stream()]
        if len(values) == 10000:
            raise RuntimeError("Bounded financial snapshot incomplete")
        rows[name] = {"count": len(values), "digest": digest(sorted(values, key=lambda r: r["id"]))}
    return rows


def wallet_trial(value: tuple, module: Any) -> dict:
    client, repo, actors = value
    owner, tenant, admin = [actors[k][1] for k in ("owner", "tenant", "other")]
    home, _ = module.setup_home(client, owner, tenant)
    personal = client.get("/api/v1/wallets/personal", headers=tenant).json()
    request = module.post(client, "wallets/topup-requests", tenant, module.money(personal, "100"))
    key = {"idempotency_key": uuid4().hex}
    path = f"admin/topup-requests/{request['id']}/approve"
    approvals = pair(client, [(f"approval-{i}", path, admin, key) for i in (1, 2)])
    observed = [result(r) for r in approvals]
    data = wallet_state(repo, actors["tenant"][0])
    approval_database = data
    unsafe = not all(
        data[k] for k in ("balanced", "reconciled", "no_duplicate_posting", "nonnegative")
    )
    success = [r for r in approvals if r.status_code == 200 and r.json().get("status") == "posted"]
    unsafe |= bool(success) and data["ledger_count"] != 1
    same = (
        len(success) == 2
        and success[0].json()["transaction_id"] == success[1].json()["transaction_id"]
    )
    unsafe |= len(success) == 2 and not same
    replay_unchanged = None
    transfer_results = []
    if len(success) == 2 and same and not unsafe:
        before = data
        replay = call(client, "approval-replay", path, admin, key)
        after = wallet_state(repo, actors["tenant"][0])
        replay_unchanged = (
            replay.status_code == 200
            and replay.json()["transaction_id"] == success[0].json()["transaction_id"]
            and before["ledger_digest"] == after["ledger_digest"]
            and before["wallet_digest"] == after["wallet_digest"]
        )
        unsafe |= (
            before["ledger_digest"] != after["ledger_digest"]
            or before["wallet_digest"] != after["wallet_digest"]
        )
        bodies = [module.money(home, "80"), module.money(home, "80")]
        transfers = pair(
            client,
            [
                (f"transfer-{i}", "wallets/transfers", tenant, body)
                for i, body in enumerate(bodies, 1)
            ],
        )
        transfer_results = [result(r) for r in transfers]
        data = wallet_state(repo, actors["tenant"][0])
        unsafe |= not all(
            data[k] for k in ("balanced", "reconciled", "no_duplicate_posting", "nonnegative")
        )
    expected = (
        [r.status_code for r in approvals] == [200, 200]
        and same
        and replay_unchanged is True
        and sorted(r["status"] for r in transfer_results) == [200, 409]
    )
    return {
        "approval_responses": observed,
        "approval_database": approval_database,
        "approval_failure_state": (
            "503_WITH_COMMITTED_POSTING"
            if any(r.status_code == 503 for r in approvals) and data["ledger_count"]
            else "503_WITHOUT_POSTING"
            if any(r.status_code == 503 for r in approvals)
            else "NO_503"
        ),
        "same_success_transaction": same,
        "same_key_replay_unchanged": replay_unchanged,
        "competing_transfers": transfer_results,
        "database": data,
        "expected_response_contract": expected,
        "unsafe_invariant": unsafe,
    }


def binding_trial(value: tuple, module: Any) -> dict:
    from eazy.domain import Principal, Role
    from eazy.management.service import ManagementService

    client, repo, actors = value
    uid, headers = actors["owner"]
    service = ManagementService(repo)
    actor = Principal(uid, Role.OWNER)
    prop = service.create_property(
        actor, {"name": "Synthetic binding race", "address": "", "description": ""}
    )
    device = service.provision_local_device(actor, "Synthetic race device", uuid4().hex)
    points = [
        service.create_child(
            actor,
            prop["id"],
            "monitoring_point",
            {
                "name": f"Synthetic point {i}",
                "description": "",
                "unit_id": None,
                "prepaid_enabled": False,
            },
        )
        for i in (1, 2)
    ]
    before = financial_fingerprint(repo)
    responses = pair(
        client,
        [
            (
                f"binding-{i}",
                f"monitoring-points/{p['id']}/device-bindings",
                headers,
                {"device_id": device["id"], "expected_version": 1},
            )
            for i, p in enumerate(points, 1)
        ],
    )
    bindings = fetch(repo.client, "deviceBindings", "device_id", device["id"])
    active = [r for r in bindings if r["status"] == "ACTIVE"]
    stored_device = repo.client.collection("devices").document(device["id"]).get().to_dict()
    stored_points = [
        repo.client.collection("monitoringPoints").document(p["id"]).get().to_dict() for p in points
    ]
    audits = [
        row
        for row in fetch(repo.client, "auditEvents", "actor_uid", uid)
        if row["action"] == "DEVICE_ASSIGNMENT_CHANGED"
    ]
    links = (
        len(active) == 1
        and stored_device is not None
        and all(p is not None for p in stored_points)
        and len(bindings) == 1
        and len(audits) == 1
        and stored_device["version"] == device["version"] + 1
        and stored_device["active_binding_id"] == active[0]["id"]
        and sum(p["active_binding_id"] == active[0]["id"] for p in stored_points) == 1
        and all(p["version"] == (2 if p["active_binding_id"] else 1) for p in stored_points)
        and active[0]["energy_epoch"] == active[0]["id"]
        and active[0]["owner_uid"] == uid
        and active[0]["property_id"] == prop["id"]
        and active[0]["device_id"] == device["id"]
        and active[0]["valid_to"] is None
        and audits[0]["target_id"] == active[0]["monitoring_point_id"]
        and all(
            p["id"] == active[0]["monitoring_point_id"]
            if p["active_binding_id"]
            else p == points[i]
            for i, p in enumerate(stored_points)
        )
    )
    financial_same = before == financial_fingerprint(repo)
    clean_unassigned = (
        not bindings and not audits and stored_device == device and stored_points == points
    )
    unsafe = not (links or clean_unassigned) or not financial_same

    def normalized(record: dict | None, fields: tuple[str, ...]) -> dict:
        if record is None:
            return {"missing": True}
        return {
            field: digest(record[field])
            if record.get(field) is not None
            and (field.endswith("_id") or field in {"id", "owner_uid", "energy_epoch"})
            else record.get(field)
            for field in fields
        }

    return {
        "responses": [result(r) for r in responses],
        "failure_state": (
            "503_WITH_ACTIVE_BINDING"
            if any(r.status_code == 503 for r in responses) and active
            else "503_WITHOUT_BINDING"
            if any(r.status_code == 503 for r in responses)
            else "NO_503"
        ),
        "active_bindings": len(active),
        "assignment_audit_count": len(audits),
        "point_versions": [p["version"] if p else None for p in stored_points],
        "device_version": stored_device["version"] if stored_device else None,
        "links_and_versions_consistent": links,
        "clean_unassigned_state_unchanged": clean_unassigned,
        "normalized_precleanup_database": {
            "device": normalized(
                stored_device, ("id", "owner_uid", "active_binding_id", "version")
            ),
            "points": [
                normalized(p, ("id", "property_id", "owner_uid", "active_binding_id", "version"))
                for p in stored_points
            ],
            "bindings": [
                normalized(
                    b,
                    (
                        "id",
                        "device_id",
                        "monitoring_point_id",
                        "property_id",
                        "owner_uid",
                        "energy_epoch",
                        "status",
                        "version",
                        "valid_from",
                        "valid_to",
                    ),
                )
                for b in bindings
            ],
            "audits": [normalized(a, ("id", "target_id", "property_id", "action")) for a in audits],
        },
        "financial_state_unchanged": financial_same,
        "expected_response_contract": sorted(r.status_code for r in responses) == [200, 409]
        and links,
        "unsafe_invariant": unsafe,
        "state_digest": digest(
            {"device": stored_device, "points": stored_points, "bindings": bindings}
        ),
    }


def capture_auth(actors: dict, expected_auth_host: str = "127.0.0.1:9099") -> dict:
    from firebase_admin import auth

    from eazy.config import Settings
    from eazy.firebase_identity import FirebaseIdentityAdapter

    settings = Settings(_env_file=None, EAZY_ENV="test")
    if settings.project_id != "demo-eazy-local" or settings.auth_host != expected_auth_host:
        raise RuntimeError("Auth state inspection must remain in the owned emulator")
    adapter = FirebaseIdentityAdapter(settings)
    try:
        return {
            label: {
                "uid_digest": digest(uid),
                "disabled": user.disabled,
                "verified": user.email_verified,
                "role": (user.custom_claims or {}).get("eazy_role"),
            }
            for label, (uid, _) in actors.items()
            for user in [auth.get_user(uid, app=adapter.app)]
        }
    finally:
        adapter.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--scenario", required=True, choices=["wallet", "binding"])
    parser.add_argument("--trials", type=int, default=50)
    parser.add_argument("--first-trial", type=int, default=1)
    parser.add_argument("--session-manifest", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if (
        not 1 <= args.trials <= 50
        or not 1 <= args.first_trial <= 50
        or args.first_trial + args.trials - 1 > 50
        or args.output.exists()
    ):
        parser.error("1–50 predeclared trials; never overwrite or replace an evidence run")
    if os.environ.get("FIREBASE_PROJECT_ID") != "demo-eazy-local":
        parser.error("Run only inside the explicit demo emulator session")
    root = args.source_root.resolve()
    if (root / ".env").exists():
        parser.error("Ambient .env is not an allowed source of configuration")
    sys.path[:0] = [str(root / "backend/src"), str(root)]
    firestore = importlib.import_module("eazy.management.firestore")
    module = importlib.import_module("backend.tests.test_wallets_emulators")
    if not Path(firestore.__file__).resolve().is_relative_to(root / "backend/src"):
        raise RuntimeError("Source shadowing detected")
    if not Path(module.__file__).resolve().is_relative_to(root / "backend/tests"):
        raise RuntimeError("Fixture source shadowing detected")
    source_hash = hashlib.sha256(Path(firestore.__file__).read_bytes()).hexdigest()
    expected_auth_host = "127.0.0.1:9099"
    session_hash = None
    if args.session_manifest:
        if not args.session_manifest.resolve().is_relative_to(Path("/tmp")):
            parser.error("Use the owned session's temporary evidence manifest")
        session_bytes = args.session_manifest.read_bytes()
        session = json.loads(session_bytes)
        if (
            session.get("project") != "demo-eazy-local"
            or session.get("cloud_credentials_selected") is not False
        ):
            parser.error("Session manifest must identify the isolated demo profile")
        expected_auth_host = session["hosts"]["auth"]
        host, separator, port = expected_auth_host.partition(":")
        if (
            host != "127.0.0.1"
            or separator != ":"
            or not port.isdigit()
            or not 1024 <= int(port) <= 65535
        ):
            parser.error("Session Auth must remain on explicit loopback")
        if os.environ.get("FIREBASE_AUTH_EMULATOR_HOST") != expected_auth_host:
            parser.error("Session Auth destination differs from the actual child environment")
        session_hash = hashlib.sha256(session_bytes).hexdigest()
    rows: list[dict] = []
    args.output.parent.mkdir(parents=True, exist_ok=True)
    plan = {
        "revision": args.revision,
        "source_root": str(root),
        "firestore_sha256": source_hash,
        "scenario": args.scenario,
        "planned_trials": args.trials,
        "first_trial": args.first_trial,
        "expected_auth_host": expected_auth_host,
        "session_manifest_sha256": session_hash,
        "project": "demo-eazy-local",
        "sdk_version": importlib.import_module("google.cloud.firestore").__version__,
        "fault_injection": False,
        "replacement_trials": False,
        "status": "PREDECLARED",
    }
    args.output.write_text(json.dumps({"plan": plan, "trials": rows}, indent=2))
    unsafe = False
    for trial in range(args.first_trial, args.first_trial + args.trials):
        observer = Observer(firestore.FirestoreUnitOfWork, firestore.FirestoreManagementRepository)
        fixture = module.live.__wrapped__()
        began = time.monotonic()
        row: dict = {"trial": trial, "result": "FAIL", "state_capture_complete": False}
        value = None
        observation_blocked = False
        try:
            value = next(fixture)
            module.wallets.__wrapped__(value)
            row.update(
                wallet_trial(value, module)
                if args.scenario == "wallet"
                else binding_trial(value, module)
            )
            # Read minimal actual Auth metadata while fixtures still exist; no email/token export.
            row["auth_state"] = capture_auth(value[2], expected_auth_host)
            row["state_capture_complete"] = True
            row["result"] = (
                "PASS"
                if row["expected_response_contract"] and not row["unsafe_invariant"]
                else "FAIL"
            )
            unsafe = bool(row["unsafe_invariant"])
        except Exception as error:
            if value is not None:
                try:
                    row["auth_state"] = capture_auth(value[2], expected_auth_host)
                    row["fallback_financial_state"] = financial_fingerprint(value[1])
                    row["fallback_auth_and_financial_capture_complete"] = True
                except Exception as capture_error:
                    row["state_capture_error_type"] = type(capture_error).__name__
            observation_blocked = True
            row.update(
                {
                    "exception_type": type(error).__name__,
                    "classification": "setup_or_observation_failure",
                }
            )
        finally:
            row.update(
                {
                    "seconds": round(time.monotonic() - began, 3),
                    "transaction_observations": observer.summary(),
                    "captured_before_fixture_teardown": row["state_capture_complete"],
                }
            )
            rows.append(row)
            args.output.write_text(json.dumps({"plan": plan, "trials": rows}, indent=2))
            try:
                fixture.close()
            except Exception as cleanup_error:
                row["cleanup_error_type"] = type(cleanup_error).__name__
                observation_blocked = True
                args.output.write_text(json.dumps({"plan": plan, "trials": rows}, indent=2))
            finally:
                observer.close()
        print(
            json.dumps(
                {
                    "trial": trial,
                    "scenario": args.scenario,
                    "result": row["result"],
                    "seconds": row["seconds"],
                    "natural_aborts": row["transaction_observations"]["naturally_observed_aborts"],
                    "unsafe_invariant": unsafe,
                }
            ),
            flush=True,
        )
        if unsafe or observation_blocked:
            break
    summary = {
        "completed": len(rows),
        "passed": sum(r["result"] == "PASS" for r in rows),
        "failed": sum(r["result"] != "PASS" for r in rows),
        "unsafe_invariant": unsafe,
        "observation_blocked": observation_blocked,
        "classification": "UNSAFE_INVARIANT"
        if unsafe
        else (
            "OBSERVATION_BLOCKED" if observation_blocked else "BOUNDED_SAMPLE_NOT_PROOF_OF_CLOSURE"
        ),
    }
    args.output.write_text(json.dumps({"plan": plan, "trials": rows, "summary": summary}, indent=2))
    print(json.dumps(summary), flush=True)
    return 3 if unsafe else (0 if not summary["failed"] else 1)


if __name__ == "__main__":
    sys.exit(main())
