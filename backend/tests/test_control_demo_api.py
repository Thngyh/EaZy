"""Local opt-in, current scope and zero database effects of synthetic demos."""

from copy import deepcopy
from uuid import uuid4

import pytest
from cloud_support import clean_cloud_environment, staging
from fastapi.testclient import TestClient
from management_support import FixtureIdentity, MemoryRepository
from pydantic import ValidationError
from telemetry_support import MemoryProjection

from eazy.config import Settings
from eazy.demonstrations.service import ControlDemonstrations
from eazy.domain import Principal, Role
from eazy.main import create_app
from eazy.management.service import ManagementService

OWNER = {"Authorization": "Bearer owner-a"}
TENANT = {"Authorization": "Bearer tenant-a"}
OTHER = {"Authorization": "Bearer owner-b"}


@pytest.fixture
def rig(monkeypatch):
    clean_cloud_environment(monkeypatch)
    repo = MemoryRepository()
    management = ManagementService(repo)
    owner, tenant = Principal("owner-a", Role.OWNER), Principal("tenant-a", Role.TENANT)
    prop = management.create_property(
        owner, {"name": "Synthetic demo", "address": "", "description": ""}
    )
    point = management.create_child(
        owner,
        prop["id"],
        "monitoring_point",
        {"name": "Prepaid demo scope", "unit_id": None, "prepaid_enabled": True},
    )
    invite = management.create_invite(owner, prop["id"], 24)
    request = management.submit_join(tenant, invite["code"])
    lease = management.decide_join(owner, request["id"], True, [], [point["id"]])
    config = Settings(_env_file=None, EAZY_ENV="test", EAZY_CONTROL_DEMO_ENABLED=True)
    identity = FixtureIdentity()
    with TestClient(
        create_app(
            config,
            verifier=identity,
            identities=identity,
            management_repository=repo,
            telemetry_projection=MemoryProjection(),
        )
    ) as client:
        clock = [0.0]
        client.app.state.control_demonstrations = ControlDemonstrations(repo, lambda: clock[0])
        yield client, repo, management, point, lease, clock


def path(point):
    return f"/api/v1/monitoring-points/{point['id']}/demonstrations/control"


def start(client, point, scenario="POSITIVE_CREDIT", previous=None, **changes):
    body = {
        "scenario": scenario,
        "operation_key": uuid4().hex,
        "expected_session_id": previous,
        "confirmed": True,
        **changes,
    }
    response = client.post(path(point), headers=OWNER, json=body)
    return response, body


def action(client, point, session, name, headers=OWNER, **changes):
    if name in {"OWNER_STOP", "OWNER_RESTORE"}:
        changes = {"confirmed": True, **changes}
    body = {"session_id": session, "operation_key": uuid4().hex, "action": name, **changes}
    return client.post(path(point) + "/actions", headers=headers, json=body), body


def test_demo_owner_tenant_stop_topup_delivery_observation_and_entire_database_unchanged(rig):
    client, repo, _, point, _, _ = rig
    before = deepcopy(repo.records)
    capability = client.get("/api/v1/demonstrations/capabilities", headers=TENANT)
    assert capability.status_code == 200 and capability.json()["control_demo"] is True
    empty = client.get(path(point), headers=TENANT)
    assert empty.status_code == 200 and empty.json()["available"] is False
    response, _ = start(client, point)
    assert response.status_code == 200
    sid = response.json()["session_id"]
    stopped, _ = action(client, point, sid, "OWNER_STOP", confirmed=True)
    assert stopped.status_code == 200 and stopped.json()["owner_stop"] is True
    topup, topup_body = action(client, point, sid, "TENANT_TOP_UP", TENANT, amount_sen=1000)
    assert topup.status_code == 200
    assert topup.json()["fixture_available_sen"] == 11000
    assert topup.json()["owner_stop"] is True and topup.json()["desired"] == "OFF"
    again = client.post(path(point) + "/actions", headers=TENANT, json=topup_body)
    assert again.status_code == 200 and again.json() == topup.json()
    queued, _ = action(client, point, sid, "QUEUE_COMMAND")
    assert queued.status_code == 200 and queued.json()["commands"][-1]["status"] == "QUEUED"
    offline, _ = action(client, point, sid, "DELIVER_COMMAND")
    assert offline.status_code == 200 and offline.json()["commands"][-1]["attempts"] == 0
    connected, _ = action(client, point, sid, "SIMULATE_CONNECT")
    assert connected.status_code == 200
    delivered, _ = action(client, point, sid, "DELIVER_COMMAND")
    assert delivered.status_code == 200 and delivered.json()["outcome"] == "SIMULATED_RECEIPT_ONLY"
    assert delivered.json()["simulated_confirmed_supply"] == "UNKNOWN"
    observed, _ = action(client, point, sid, "ACK_COMMAND")
    assert observed.status_code == 200 and observed.json()["simulated_confirmed_supply"] == "OFF"
    assert observed.json()["physically_confirmed_supply"] == "UNKNOWN"
    assert observed.json()["credit_percent"] is None
    assert observed.json()["non_posting"] is True and repo.records == before


@pytest.mark.parametrize("scenario", ["ZERO_UNRESOLVED", "ZERO_FIXTURE_EVALUATED", "SAFETY_LOCKED"])
def test_blocked_restore_and_explicit_fixture_transfer_status_never_become_production_policy(
    rig, scenario
):
    client, repo, _, point, _, _ = rig
    before = deepcopy(repo.records)
    response, _ = start(client, point, scenario)
    assert response.status_code == 200
    value = response.json()
    sid = value["session_id"]
    expected = "UNKNOWN" if scenario == "ZERO_UNRESOLVED" else "OFF"
    assert value["desired"] == expected and value["reference_cycle"] == "UNAPPROVED_NOT_INFERRED"
    action(client, point, sid, "OWNER_STOP", confirmed=True)
    restore, _ = action(client, point, sid, "OWNER_RESTORE")
    assert restore.status_code == 200 and restore.json()["outcome"] == "SIMULATED_RESTORE_BLOCKED"
    assert restore.json()["owner_stop"] is True
    assert restore.json()["physically_confirmed_supply"] == "UNKNOWN" and repo.records == before


def test_restart_idempotency_old_tab_and_point_configuration_change_are_safe(rig):
    client, repo, management, point, _, _ = rig
    before = deepcopy(repo.records)
    response, body = start(client, point)
    assert response.status_code == 200
    sid = response.json()["session_id"]
    retry = client.post(path(point), headers=OWNER, json=body)
    assert retry.status_code == 200 and retry.json()["session_id"] == sid
    stale, _ = start(client, point, "ZERO_UNRESOLVED")
    assert stale.status_code == 409
    response, _ = start(client, point, "ZERO_UNRESOLVED", sid)
    new_sid = response.json()["session_id"]
    old_tab, _ = action(client, point, sid, "OWNER_STOP", confirmed=True)
    assert old_tab.status_code == 409 and repo.records == before
    management.edit(
        Principal("owner-a", Role.OWNER),
        "monitoring_point",
        point["id"],
        {"prepaid_enabled": False},
        1,
    )
    changed = client.get(path(point), headers=TENANT)
    assert changed.status_code == 409
    response, _ = start(client, point, "ZERO_FIXTURE_EVALUATED", new_sid)
    assert response.status_code == 200 and response.json()["desired"] == "ON"
    assert response.json()["prepaid_enabled"] is False
    topup, _ = action(
        client, point, response.json()["session_id"], "TENANT_TOP_UP", TENANT, amount_sen=1000
    )
    assert topup.status_code == 409


def test_current_tenancy_revocation_denies_cached_read_action_and_same_key_replay(rig):
    client, repo, management, point, lease, _ = rig
    response, _ = start(client, point)
    sid = response.json()["session_id"]
    funded, body = action(client, point, sid, "TENANT_TOP_UP", TENANT, amount_sen=1000)
    assert funded.status_code == 200
    management.end_tenancy(Principal("owner-a", Role.OWNER), lease["id"], 1, "Synthetic revocation")
    before = deepcopy(repo.records)
    assert client.get(path(point), headers=TENANT).status_code == 404
    assert client.post(path(point) + "/actions", headers=TENANT, json=body).status_code == 404
    assert client.get(path(point), headers=OWNER).json()["fixture_available_sen"] == 11000
    assert repo.records == before


@pytest.mark.parametrize(
    "name",
    [
        "OWNER_STOP",
        "OWNER_RESTORE",
        "QUEUE_COMMAND",
        "DELIVER_COMMAND",
        "ACK_COMMAND",
        "EXPIRE_COMMAND",
        "SIMULATE_CONNECT",
        "SIMULATE_DISCONNECT",
    ],
)
def test_tenant_cannot_run_owner_or_device_simulation_actions(rig, name):
    client, repo, _, point, _, _ = rig
    response, _ = start(client, point)
    before = deepcopy(repo.records)
    result, _ = action(
        client,
        point,
        response.json()["session_id"],
        name,
        TENANT,
        **({"confirmed": True} if name == "OWNER_STOP" else {}),
    )
    assert result.status_code == 403
    assert client.get(path(point), headers=OWNER).json()["history"] == response.json()["history"]
    assert repo.records == before


def test_foreign_owner_and_unauthenticated_requests_do_not_disclose_or_mutate_demo(rig):
    client, repo, _, point, _, _ = rig
    before = deepcopy(repo.records)
    response, body = start(client, point)
    assert response.status_code == 200
    assert client.get(path(point), headers=OTHER).status_code == 404
    assert client.post(path(point), headers=OTHER, json=body).status_code == 404
    assert client.get(path(point)).status_code == 401
    assert client.post(path(point), headers=TENANT, json=body).status_code == 403
    assert repo.records == before


@pytest.mark.parametrize("amount", [True, False, 0, -1, 1.5, "1000", 100001])
def test_invalid_money_never_changes_synthetic_or_database_balances(rig, amount):
    client, repo, _, point, _, _ = rig
    response, _ = start(client, point)
    before = deepcopy(repo.records)
    result, _ = action(
        client, point, response.json()["session_id"], "TENANT_TOP_UP", TENANT, amount_sen=amount
    )
    assert result.status_code == 422
    assert client.get(path(point), headers=OWNER).json()["fixture_available_sen"] == 10000
    assert repo.records == before


@pytest.mark.parametrize("confirmation", [False, 1, "true", None])
def test_start_requires_real_boolean_confirmation(rig, confirmation):
    client, repo, _, point, _, _ = rig
    before = deepcopy(repo.records)
    response, _ = start(client, point, confirmed=confirmation)
    assert response.status_code == 422 and repo.records == before
    assert client.get(path(point), headers=OWNER).json()["available"] is False


def test_expiry_never_executes_command_and_session_expiry_is_not_auth_revocation(rig):
    client, _, _, point, _, clock = rig
    response, _ = start(client, point)
    sid = response.json()["session_id"]
    action(client, point, sid, "SIMULATE_CONNECT")
    action(client, point, sid, "QUEUE_COMMAND")
    expired, body = action(client, point, sid, "EXPIRE_COMMAND")
    assert expired.status_code == 200 and expired.json()["commands"][-1]["status"] == "EXPIRED"
    assert expired.json()["simulated_confirmed_supply"] == "UNKNOWN"
    retry = client.post(path(point) + "/actions", headers=OWNER, json=body)
    assert retry.status_code == 200 and retry.json()["demo_clock_offset_seconds"] == 31
    clock[0] += 901
    empty = client.get(path(point), headers=TENANT)
    assert empty.status_code == 200 and empty.json()["available"] is False
    old, _ = action(client, point, sid, "OWNER_STOP", confirmed=True)
    assert old.status_code == 409
    assert client.get("/api/v1/me", headers=TENANT).status_code == 200


@pytest.mark.parametrize("enabled", [False, True])
def test_disabled_and_runtime_reconfigured_profile_fail_closed_without_activation(
    monkeypatch, enabled
):
    clean_cloud_environment(monkeypatch)
    identity, repository = FixtureIdentity(), MemoryRepository()
    config = Settings(_env_file=None, EAZY_ENV="test", EAZY_CONTROL_DEMO_ENABLED=enabled)
    with TestClient(
        create_app(
            config,
            verifier=identity,
            identities=identity,
            management_repository=repository,
            telemetry_projection=MemoryProjection(),
        )
    ) as client:
        if enabled:
            client.app.state.settings = config.model_copy(update={"control_demo_enabled": False})
        capability = client.get("/api/v1/demonstrations/capabilities", headers=OWNER)
        assert capability.status_code == 200 and capability.json()["control_demo"] is False
        assert (
            client.get(
                f"/api/v1/monitoring-points/{'a' * 32}/demonstrations/control", headers=OWNER
            ).status_code
            == 409
        )
        assert not repository.records


def test_staging_rejects_flag_and_excludes_demo_routes(monkeypatch):
    clean_cloud_environment(monkeypatch)
    with pytest.raises(ValidationError):
        staging(EAZY_CONTROL_DEMO_ENABLED=True)
    identity = FixtureIdentity()
    with TestClient(
        create_app(
            staging(),
            verifier=identity,
            identities=identity,
            management_repository=MemoryRepository(),
            telemetry_projection=MemoryProjection(),
        )
    ) as client:
        assert client.get("/api/v1/demonstrations/capabilities", headers=OWNER).status_code == 404
    copied = Settings(_env_file=None).model_copy(
        update={"control_demo_enabled": True, "project_id": "eazy-1d9af"}
    )
    with pytest.raises(ValueError):
        create_app(copied)
