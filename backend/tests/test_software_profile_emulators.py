"""Genuine combined Local profile: manual Wallet, advisory, fictional control/inbox.

The70-day history is a controlled operator fixture, not acquired hardware history.
Enabling approved manual simulation must never give advice/control financial power.
"""

import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from analysis_support import seed_history
from backend.tools.concurrency_evidence import capture_auth, digest, financial_fingerprint
from fastapi.testclient import TestClient
from test_management_emulators import live  # noqa: F401

from eazy.analysis.synthetic import daily_values
from eazy.config import Settings
from eazy.domain import Principal, Role
from eazy.main import create_app
from eazy.management.service import ManagementService
from eazy.telemetry.rtdb import RtdbProjection

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


def test_real_auth_combined_profile_keeps_advice_control_and_mock_delivery_non_posting(
    live,  # noqa: F811
    tmp_path,
):
    original, repository, actors = live
    evidence = {"actual_emulators": True, "controlled_history_not_physical": True, "outcomes": {}}
    try:
        now = datetime.now(UTC)
        owner = Principal(actors["owner"][0], Role.OWNER)
        tenant = Principal(actors["tenant"][0], Role.TENANT)
        management = ManagementService(repository, clock=lambda: now - timedelta(days=100))
        prop = management.create_property(owner, {"name": "Combined synthetic software profile"})
        point = management.create_child(
            owner,
            prop["id"],
            "monitoring_point",
            {"name": "Synthetic fixture", "prepaid_enabled": True, "unit_id": None},
        )
        device = management.provision_local_device(owner, "Synthetic history identity", uuid4().hex)
        point = management.bind_device(owner, point["id"], device["id"], point["version"])
        invite = management.create_invite(owner, prop["id"], 24)
        request = management.submit_join(tenant, invite["code"])
        lease = management.decide_join(owner, request["id"], True, [], [point["id"]])
        values = daily_values()
        values[50] = 30.0
        seed_history(repository, point, values, now=now)
        config = Settings(
            _env_file=None,
            EAZY_ENV="test",
            EAZY_FINANCIAL_SIMULATION=True,
            EAZY_TEST_VERIFIER_UIDS=actors["other"][0],
            EAZY_ANALYSIS_ENABLED=True,
            EAZY_CONTROL_DEMO_ENABLED=True,
        )
        config.validate_profile()
        with TestClient(
            create_app(
                config,
                management_repository=repository,
                telemetry_projection=RtdbProjection(config),
            )
        ) as client:
            tenant_headers, owner_headers, verifier_headers = [
                actors[name][1] for name in ["tenant", "owner", "other"]
            ]

            def post(path, payload, headers=tenant_headers):
                result = client.post("/api/v1/" + path, headers=headers, json=payload)
                assert result.status_code in {200, 201}
                return result.json()

            baseline_money = financial_fingerprint(repository)
            personal = client.get("/api/v1/wallets/personal", headers=tenant_headers).json()
            operation = post(
                "wallets/topup-requests",
                {
                    "destination_wallet_id": personal["id"],
                    "amount": "100",
                    "idempotency_key": uuid4().hex,
                },
            )
            decision = {"idempotency_key": uuid4().hex}
            approved = post(
                f"admin/topup-requests/{operation['id']}/approve", decision, verifier_headers
            )
            assert approved["status"] == "posted"
            money = financial_fingerprint(repository)
            assert (
                money["ledgerTransactions"]["count"]
                == baseline_money["ledgerTransactions"]["count"] + 1
            )
            base = f"monitoring-points/{point['id']}"
            capabilities = [
                client.get("/api/v1/" + route, headers=owner_headers).json()
                for route in ["analysis/capabilities", "demonstrations/capabilities"]
            ]
            assert capabilities[0]["enabled"] is True and capabilities[1]["control_demo"] is True
            evaluation = post(base + "/analysis/evaluate", {})
            assert evaluation["advisory_only"] is True and evaluation["non_posting"] is True
            assert evaluation["dataset"]["consecutive_days_through_yesterday"] == 70
            assert evaluation["data_origin"] == "SIMULATED" and len(evaluation["anomalies"]) == 1
            scenario = post(
                base + "/demonstrations/control",
                {"scenario": "POSITIVE_CREDIT", "operation_key": uuid4().hex, "confirmed": True},
                owner_headers,
            )
            action = {
                "session_id": scenario["session_id"],
                "operation_key": uuid4().hex,
                "action": "TENANT_TOP_UP",
                "amount_sen": 5000,
            }
            fictional = post(base + "/demonstrations/control/actions", action)
            replay = post(base + "/demonstrations/control/actions", action)
            assert fictional["fixture_available_sen"] == replay["fixture_available_sen"] == 15000
            assert fictional["physically_confirmed_supply"] == "UNKNOWN"
            assert sum(row["kind"] == "SIMULATED_TOP_UP" for row in replay["history"]) == 1
            notices = post(base + "/notifications/refresh", {"source": "ANALYSIS"})
            assert len(notices["created"]) == 1
            assert post(base + "/notifications/refresh", {"source": "ANALYSIS"})["created"] == []
            identifier = notices["created"][0]
            read = post(base + f"/notifications/{identifier}/read", {})
            delivery = post(base + f"/notifications/{identifier}/deliver-mock", {})
            assert (
                read["read_at"] is not None and delivery["delivery_status"] == "SIMULATED_DELIVERED"
            )
            assert post(base + f"/notifications/{identifier}/deliver-mock", {}) == delivery
            assert financial_fingerprint(repository) == money
            balance = client.get("/api/v1/wallets/personal", headers=tenant_headers)
            assert balance.status_code == 200 and balance.json()["available_sen"] == 10000
            management.end_tenancy(owner, lease["id"], 1, "Synthetic combined-scope revocation")
            revoked = [
                client.get("/api/v1/" + base + suffix, headers=tenant_headers).status_code
                for suffix in ["/analysis", "/notifications", "/demonstrations/control"]
            ]
            assert revoked == [404, 404, 404]
            assert (
                client.get("/api/v1/wallets/personal", headers=tenant_headers).json()[
                    "available_sen"
                ]
                == 10000
            )
            assert financial_fingerprint(repository) == money
            evidence["outcomes"] = {
                "all_feature_flags_enabled_same_app": True,
                "manual_wallet_sen": 10000,
                "independent_fictional_credit_sen": 15000,
                "new_manual_ledger_count": 1,
                "advisory_control_inbox_financial_fingerprint_unchanged": True,
                "same_token_revoked_scopes": revoked,
            }
    finally:
        evidence["precleanup_auth"] = capture_auth(actors, original.app.state.settings.auth_host)
        evidence["precleanup_financial"] = financial_fingerprint(repository)
        evidence["source_scope_digest"] = digest(evidence["outcomes"])
        (tmp_path / "combined-software-profile-evidence.json").write_text(
            json.dumps(evidence, indent=2) + "\n"
        )
