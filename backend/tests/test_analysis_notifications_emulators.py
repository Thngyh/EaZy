"""Genuine SDK/emulator identity + synthetic operator history + durable inbox.

History is an explicit controlled aggregate fixture, NOT physical measurements or
proof the simulator acquired70 real days. No rule/claims/ledger behavior changes.
Capture sanitized state evidence before fixture cleanup even on assertion failure.
"""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from analysis_support import seed_history
from backend.tools.concurrency_evidence import digest, financial_fingerprint
from fastapi.testclient import TestClient
from test_management_emulators import live  # noqa: F401

from eazy.analysis.synthetic import daily_values
from eazy.config import Settings
from eazy.domain import Principal, Role
from eazy.main import create_app
from eazy.management.service import ManagementService
from eazy.telemetry.rtdb import RtdbProjection

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


def state(repository):
    result = {}
    for collection in repository.client.collections():
        docs = list(collection.limit(2001).stream())
        assert len(docs) <= 2000
        result[collection.id] = {doc.id: doc.to_dict() for doc in docs}
    return result


def test_real_auth_analysis_concurrent_immutable_evaluation_mock_inbox_and_revocation(
    live,  # noqa: F811
    tmp_path,
):
    _, repository, actors = live
    now = datetime.now(UTC)
    owner, tenant = (
        Principal(actors["owner"][0], Role.OWNER),
        Principal(actors["tenant"][0], Role.TENANT),
    )
    management = ManagementService(repository, clock=lambda: now - timedelta(days=100))
    prop = management.create_property(
        owner, {"name": "Synthetic analysis", "address": "", "description": ""}
    )
    point = management.create_child(
        owner,
        prop["id"],
        "monitoring_point",
        {"name": "Controlled aggregate fixture", "prepaid_enabled": False, "unit_id": None},
    )
    device = management.provision_local_device(owner, "Synthetic local analysis", uuid4().hex)
    point = management.bind_device(owner, point["id"], device["id"], point["version"])
    invite = management.create_invite(owner, prop["id"], 24)
    request = management.submit_join(tenant, invite["code"])
    lease = management.decide_join(owner, request["id"], True, [], [point["id"]])
    values = daily_values()
    values[50] = 30.0
    seed_history(repository, point, values, now=now)
    config = Settings(_env_file=None, EAZY_ENV="test", EAZY_ANALYSIS_ENABLED=True)
    before, money = state(repository), financial_fingerprint(repository)
    evidence = {
        "genuine_auth_firestore_rtdb": True,
        "dataset": "SYNTHETIC_OPERATOR_AGGREGATE_FIXTURE_NOT_HARDWARE_OR_70_DAY_INGESTION",
        "before_collection_digests": {key: digest(value) for key, value in before.items()},
        "outcomes": {},
    }
    try:
        with TestClient(
            create_app(
                config,
                management_repository=repository,
                telemetry_projection=RtdbProjection(config),
            )
        ) as client:
            base = f"/api/v1/monitoring-points/{point['id']}"
            headers = actors["tenant"][1]
            view = client.get(base + "/analysis", headers=headers)
            evidence["outcomes"]["analysis_read"] = view.status_code
            assert view.status_code == 200
            assert view.json()["advisory_only"] is True and view.json()["non_posting"] is True
            assert view.json()["data_origin"] == "SIMULATED"
            assert view.json()["dataset"]["consecutive_days_through_yesterday"] == 70
            assert len(view.json()["anomalies"]) == 1
            assert state(repository) == before
            with ThreadPoolExecutor(max_workers=2) as pool:
                evaluations = list(
                    pool.map(
                        lambda _: client.post(
                            base + "/analysis/evaluate", headers=headers, json={}
                        ),
                        range(2),
                    )
                )
            evidence["outcomes"]["concurrent_evaluations"] = [r.status_code for r in evaluations]
            assert [r.status_code for r in evaluations] == [200, 200]
            assert evaluations[0].json()["id"] == evaluations[1].json()["id"]
            ids = []
            for _ in range(2):
                made = client.post(
                    base + "/notifications/refresh", headers=headers, json={"source": "ANALYSIS"}
                )
                assert made.status_code == 200
                ids.append(made.json()["created"])
            assert len(ids[0]) == 1 and ids[1] == []
            identifier = ids[0][0]
            assert (
                client.get(base + "/notifications", headers=actors["owner"][1]).json()["items"]
                == []
            )
            read = client.post(
                base + "/notifications/" + identifier + "/read", headers=headers, json={}
            )
            assert read.status_code == 200 and read.json()["read_at"] is not None
            delivery = client.post(
                base + "/notifications/" + identifier + "/deliver-mock", headers=headers, json={}
            )
            assert delivery.status_code == 200
            assert (
                delivery.json()["delivery_status"] == "SIMULATED_DELIVERED"
                and delivery.json()["attempts"] == 1
            )
            replay = client.post(
                base + "/notifications/" + identifier + "/deliver-mock", headers=headers, json={}
            )
            assert replay.json() == delivery.json()
            after = state(repository)
            assert all(after[key] == value for key, value in before.items())
            assert set(after) - set(before) == {"analysisRuns", "notificationIntents"}
            assert len(after["analysisRuns"]) == len(after["notificationIntents"]) == 1
            assert financial_fingerprint(repository) == money
            # No fake roles/SDK responses: current tenancy, not stale token claims, revokes access.
            management.end_tenancy(owner, lease["id"], 1, "Synthetic current-scope revocation")
            revoked = state(repository)
            statuses = [
                client.get(base + suffix, headers=headers).status_code
                for suffix in ["/analysis", "/analysis/history", "/notifications"]
            ]
            statuses.append(
                client.post(
                    base + "/notifications/" + identifier + "/deliver-mock",
                    headers=headers,
                    json={},
                ).status_code
            )
            assert statuses == [404, 404, 404, 404]
            assert client.get("/api/v1/me", headers=headers).status_code == 200
            assert state(repository) == revoked and financial_fingerprint(repository) == money
            evidence["outcomes"].update(
                {
                    "revoked_same_token": statuses,
                    "persisted_evaluations": 1,
                    "persisted_notifications": 1,
                    "mock_attempts": 1,
                    "external_delivery": False,
                    "financial_state_unchanged": True,
                    "unrelated_collections_unchanged": True,
                }
            )
    finally:
        remaining = state(repository)
        evidence["pre_cleanup_collection_digests"] = {
            key: digest(value) for key, value in remaining.items()
        }
        evidence["pre_cleanup_collection_counts"] = {
            key: len(value) for key, value in remaining.items()
        }
        evidence["financial_fingerprint"] = financial_fingerprint(repository)
        (tmp_path / "analysis-notification-emulator-evidence.json").write_text(
            json.dumps(evidence, indent=2) + "\n"
        )
