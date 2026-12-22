"""Actual Firebase identity/scope, synthetic-only effects, unchanged Firestore data."""

import json
from uuid import uuid4

import pytest
from backend.tools.concurrency_evidence import digest, financial_fingerprint
from fastapi.testclient import TestClient
from test_management_emulators import live  # noqa: F401

from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.main import create_app
from eazy.management.service import ManagementService
from eazy.telemetry.rtdb import RtdbProjection

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


def database_digest(repository):
    state = {}
    for collection in repository.client.collections():
        rows = list(collection.limit(2001).stream())
        assert len(rows) <= 2000, "Bounded evidence collection exceeded"
        state[collection.id] = {row.id: row.to_dict() for row in rows}
    return digest(state)


def test_real_auth_demo_loss_replay_current_tenancy_and_zero_financial_or_database_effects(
    live,  # noqa: F811
    tmp_path,
    monkeypatch,
):
    _, repository, actors = live
    owner, tenant = (
        Principal(actors["owner"][0], Role.OWNER),
        Principal(actors["tenant"][0], Role.TENANT),
    )
    management = ManagementService(repository)
    prop = management.create_property(
        owner, {"name": "Synthetic control fixture", "address": "", "description": ""}
    )
    point = management.create_child(
        owner,
        prop["id"],
        "monitoring_point",
        {"name": "Fictional prepaid scope", "unit_id": None, "prepaid_enabled": True},
    )
    monitoring = management.create_child(
        owner,
        prop["id"],
        "monitoring_point",
        {"name": "Monitoring only", "unit_id": None, "prepaid_enabled": False},
    )
    invite = management.create_invite(owner, prop["id"], 24)
    request = management.submit_join(tenant, invite["code"])
    lease = management.decide_join(owner, request["id"], True, [], [point["id"], monitoring["id"]])
    config = Settings(_env_file=None, EAZY_ENV="test", EAZY_CONTROL_DEMO_ENABLED=True)
    before, money = database_digest(repository), financial_fingerprint(repository)
    with TestClient(
        create_app(
            config, management_repository=repository, telemetry_projection=RtdbProjection(config)
        )
    ) as client:
        base = f"/api/v1/monitoring-points/{point['id']}/demonstrations/control"
        started = client.post(
            base,
            headers=actors["owner"][1],
            json={"scenario": "POSITIVE_CREDIT", "operation_key": uuid4().hex, "confirmed": True},
        )
        assert started.status_code == 200
        sid = started.json()["session_id"]

        def action(name, actor="owner", **changes):
            return {"session_id": sid, "operation_key": uuid4().hex, "action": name, **changes}

        stopped = client.post(
            base + "/actions", headers=actors["owner"][1], json=action("OWNER_STOP", confirmed=True)
        )
        assert stopped.status_code == 200 and stopped.json()["owner_stop"] is True
        model = client.app.state.control_demonstrations
        original = model.snapshot
        loss = []

        def lose_once(actor, key, entry, outcome=None):
            result = original(actor, key, entry, outcome)
            if outcome == "SIMULATED_TOP_UP_RECORDED" and not loss:
                loss.append(True)
                raise AppError(
                    "INJECTED_DEMO_LOSS", "Injected loss after synthetic-only effect.", 503, True
                )
            return result

        monkeypatch.setattr(model, "snapshot", lose_once)
        body = action("TENANT_TOP_UP", amount_sen=1000)
        failed = client.post(base + "/actions", headers=actors["tenant"][1], json=body)
        assert failed.status_code == 503 and failed.json()["error"]["retryable"] is True
        read = client.get(base, headers=actors["owner"][1])
        assert read.status_code == 200 and read.json()["fixture_available_sen"] == 11000
        replay = client.post(base + "/actions", headers=actors["tenant"][1], json=body)
        assert replay.status_code == 200 and replay.json()["fixture_available_sen"] == 11000
        assert sum(e["kind"] == "SIMULATED_TOP_UP" for e in replay.json()["history"]) == 1
        assert replay.json()["owner_stop"] is True
        assert replay.json()["physically_confirmed_supply"] == "UNKNOWN"
        assert (
            client.post(
                base + "/actions",
                headers=actors["tenant"][1],
                json=action("OWNER_RESTORE", confirmed=True),
            ).status_code
            == 403
        )
        assert client.get(base, headers=actors["other"][1]).status_code == 404
        assert database_digest(repository) == before and financial_fingerprint(repository) == money
        management.end_tenancy(owner, lease["id"], 1, "Synthetic demo revocation")
        after_revoke = database_digest(repository)
        assert client.get(base, headers=actors["tenant"][1]).status_code == 404
        assert (
            client.post(base + "/actions", headers=actors["tenant"][1], json=body).status_code
            == 404
        )
        assert client.get("/api/v1/me", headers=actors["tenant"][1]).status_code == 200
        assert client.get(base, headers=actors["owner"][1]).json()["fixture_available_sen"] == 11000
        assert database_digest(repository) == after_revoke
    assert financial_fingerprint(repository) == money
    (tmp_path / "control-demo-acceptance.json").write_text(
        json.dumps(
            {
                "genuine_auth_firestore_rtdb_emulators": True,
                "injected_response_loss_statuses": [failed.status_code, replay.status_code],
                "fictional_credit_sen": 11000,
                "one_synthetic_top_up": True,
                "owner_stop_preserved": True,
                "all_firestore_data_unchanged_by_demo": True,
                "before_demo_database_digest": before,
                "financial_fingerprint": money,
                "financial_state_unchanged_after_scope_revocation": True,
                "tenant_same_token_revoked_read_and_replay": 404,
                "physical_state": "UNKNOWN",
                "real_posting": False,
            },
            indent=2,
        )
        + "\n"
    )
