import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from management_support import FixtureIdentity, MemoryRepository, seed_legacy_scope

from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.main import create_app
from eazy.management.service import ManagementService


@pytest.fixture
def system():
    repository = MemoryRepository()
    identity = FixtureIdentity()
    with TestClient(
        create_app(
            Settings(_env_file=None, EAZY_ENV="test"),
            verifier=identity,
            identities=identity,
            management_repository=repository,
        )
    ) as client:
        yield repository, client, ManagementService(repository)


def headers(uid):
    return {"Authorization": "Bearer " + uid}


def create(client, path, body, uid="owner-a"):
    actor = Principal(uid, client.app.state.authentication.identities.current_role(uid))
    legacy = seed_legacy_scope(client.app.state.management_repository, actor, path, body)
    if legacy is not None:
        return legacy
    r = client.post("/api/v1/" + path, headers=headers(uid), json=body)
    assert r.status_code in {200, 201}, (r.status_code, r.text)
    return r.json()


def setup_scope(client, service):
    prop = create(client, "properties", {"name": "Home A"})
    unit = create(client, f"properties/{prop['id']}/units", {"name": "Unit 1"})
    point = create(
        client,
        f"properties/{prop['id']}/monitoring-points",
        {"name": "Any free name", "unit_id": unit["id"], "prepaid_enabled": True},
    )
    device = service.provision_local_device(
        Principal("owner-a", Role.OWNER), "Local meter", uuid4().hex
    )
    point = create(
        client,
        f"monitoring-points/{point['id']}/device-bindings",
        {"device_id": device["id"], "expected_version": point["version"]},
    )
    return prop, unit, point, device


def join(client, prop, uid="tenant-a"):
    invite = create(client, f"properties/{prop['id']}/join-codes", {})
    request = create(client, "join-requests", {"code": invite["code"]}, uid)
    return invite, request


def test_owner_isolation_stale_updates_and_critical_input_rejection(system):
    repo, client, _ = system
    prop = create(client, "properties", {"name": "Home A", "address": "Original"})
    for method in ["get", "patch"]:
        kwargs = {"json": {"name": "Stolen", "expected_version": 1}} if method == "patch" else {}
        assert (
            getattr(client, method)(
                f"/api/v1/properties/{prop['id']}", headers=headers("owner-b"), **kwargs
            ).status_code
            == 404
        )
    assert (
        client.post(
            "/api/v1/properties",
            headers=headers("tenant-a"),
            json={
                "name": "No",
                "usage": "RENTAL",
                "billing_mode": "MONITORING_ONLY",
                "idempotency_key": "tenant_create_denied_01",
            },
        ).status_code
        == 403
    )
    for extra in ({"balance": 500}, {"owner_uid": "owner-b"}, {"version": 100}):
        r = client.patch(
            f"/api/v1/properties/{prop['id']}",
            headers=headers("owner-a"),
            json={"name": "Home", "expected_version": 1, **extra},
        )
        assert r.status_code == 422
    r = client.patch(
        f"/api/v1/properties/{prop['id']}",
        headers=headers("owner-a"),
        json={"name": "Renamed", "expected_version": 1},
    )
    assert r.status_code == 200 and r.json()["address"] == "Original"
    stale = client.patch(
        f"/api/v1/properties/{prop['id']}",
        headers=headers("owner-a"),
        json={"name": "Old tab", "expected_version": 1},
    )
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "STALE_VERSION"
    assert len([v for (c, k), v in repo.records.items() if c == "properties"]) == 1


def test_free_names_parent_validation_and_no_financial_records(system):
    repo, client, service = system
    p, unit, point, _ = setup_scope(client, service)
    other = create(client, "properties", {"name": "Other"})
    bad = client.post(
        f"/api/v1/properties/{other['id']}/monitoring-points",
        headers=headers("owner-a"),
        json={"name": "Kitchen", "unit_id": unit["id"]},
    )
    assert bad.status_code == 409
    assert (
        client.patch(
            f"/api/v1/units/{unit['id']}",
            headers=headers("owner-b"),
            json={"name": "No", "expected_version": 1},
        ).status_code
        == 404
    )
    assert point["name"] == "Any free name" and point["coverage_status"] == "UNVERIFIED"
    assert point["prepaid_enabled"] is True
    assert (
        client.post(
            f"/api/v1/properties/{p['id']}/monitoring-points",
            headers=headers("owner-a"),
            json={"name": "Aircond", "circuit_type": "ROOM"},
        ).status_code
        == 422
    )
    assert not {"homeWallets", "personalWallets", "ledgerJournals", "assessments"} & {
        c for c, k in repo.records
    }
    assert (
        client.get("/api/v1/properties/not-a-valid-id", headers=headers("owner-a")).status_code
        == 422
    )


def test_pending_rejected_and_explicit_scopes(system):
    repo, client, service = system
    prop, unit, point, device = setup_scope(client, service)
    omitted = create(client, f"properties/{prop['id']}/monitoring-points", {"name": "Other point"})
    _, request = join(client, prop)
    assert request["status"] == "PENDING"
    assert (
        client.get(f"/api/v1/properties/{prop['id']}", headers=headers("tenant-a")).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/join-requests/{request['id']}/approve", headers=headers("owner-b"), json={}
        ).status_code
        == 404
    )
    lease = create(
        client,
        f"join-requests/{request['id']}/approve",
        {"unit_ids": [unit["id"]], "monitoring_point_ids": [point["id"]]},
    )
    for path in [
        f"properties/{prop['id']}",
        f"units/{unit['id']}",
        f"monitoring-points/{point['id']}",
        f"devices/{device['id']}",
    ]:
        assert client.get("/api/v1/" + path, headers=headers("tenant-a")).status_code == 200
    assert (
        client.get(
            f"/api/v1/monitoring-points/{omitted['id']}", headers=headers("tenant-a")
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/properties/{prop['id']}/tenancies", headers=headers("tenant-a")
        ).status_code
        == 403
    )
    _, rejected = join(client, prop, "tenant-b")
    create(client, f"join-requests/{rejected['id']}/reject", {})
    assert (
        client.get(f"/api/v1/properties/{prop['id']}", headers=headers("tenant-b")).status_code
        == 404
    )
    assert lease["status"] == "ACTIVE"


def test_end_tenancy_revokes_every_scope_with_same_identity_and_retains_history(system):
    repo, client, service = system
    prop, unit, point, device = setup_scope(client, service)
    _, request = join(client, prop)
    lease = create(
        client,
        f"join-requests/{request['id']}/approve",
        {"unit_ids": [unit["id"]], "monitoring_point_ids": [point["id"]]},
    )
    ended = create(client, f"tenancies/{lease['id']}/end", {"expected_version": 1})
    assert ended["auth_version"] == 2 and ended["status"] == "ENDED"
    for path in [
        f"properties/{prop['id']}",
        f"units/{unit['id']}",
        f"monitoring-points/{point['id']}",
        f"devices/{device['id']}",
        f"tenancies/{lease['id']}",
    ]:
        assert client.get("/api/v1/" + path, headers=headers("tenant-a")).status_code == 404
    assert client.get("/api/v1/properties", headers=headers("tenant-a")).json()["items"] == []
    assert repo.records["tenancies", lease["id"]]["status"] == "ENDED"
    assert (
        client.get(
            f"/api/v1/join-requests/{request['id']}", headers=headers("tenant-a")
        ).status_code
        == 200
    )
    assert (
        client.get(f"/api/v1/tenancies/{lease['id']}", headers=headers("owner-a")).status_code
        == 200
    )


def test_concurrent_approval_is_one_membership_and_multiple_tenants_can_share_unit(system):
    repo, client, service = system
    prop, unit, point, _ = setup_scope(client, service)
    _, request = join(client, prop)
    p = Principal("owner-a", Role.OWNER)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda _: service.decide_join(p, request["id"], True, [unit["id"]], [point["id"]]),
                range(2),
            )
        )
    assert results[0]["id"] == results[1]["id"]
    assert len([v for (c, k), v in repo.records.items() if c == "tenancies"]) == 1
    _, second = join(client, prop, "tenant-b")
    create(client, f"join-requests/{second['id']}/approve", {"unit_ids": [unit["id"]]})
    assert len([v for (c, k), v in repo.records.items() if c == "tenancies"]) == 2


def test_invitation_hash_rate_limit_expiry_and_revocation(system):
    repo, client, service = system
    prop = create(client, "properties", {"name": "Home"})
    invite = create(client, f"properties/{prop['id']}/join-codes", {})
    assert invite["code"] not in json.dumps(list(repo.records.values()))
    listing = client.get(
        f"/api/v1/properties/{prop['id']}/join-codes", headers=headers("owner-a")
    ).json()
    assert "code" not in listing["items"][0]
    create(
        client, f"properties/{prop['id']}/join-codes/{invite['id']}/revoke", {"expected_version": 1}
    )
    assert (
        client.post(
            "/api/v1/join-requests", headers=headers("tenant-a"), json={"code": invite["code"]}
        ).status_code
        == 422
    )
    for _ in range(4):
        assert (
            client.post(
                "/api/v1/join-requests", headers=headers("tenant-a"), json={"code": "x" * 43}
            ).status_code
            == 422
        )
    assert (
        client.post(
            "/api/v1/join-requests", headers=headers("tenant-a"), json={"code": "x" * 43}
        ).status_code
        == 429
    )
    clock = datetime.now(UTC) + timedelta(days=8)
    later = ManagementService(repo, clock=lambda: clock)
    with pytest.raises(AppError) as error:
        later.submit_join(Principal("tenant-b", Role.TENANT), invite["code"])
    assert error.value.status == 422


def test_device_ownership_conflicts_replacement_history_and_capability(system):
    repo, client, service = system
    prop, unit, point, original = setup_scope(client, service)
    other_point = create(client, f"properties/{prop['id']}/monitoring-points", {"name": "Second"})
    assert (
        client.post(
            f"/api/v1/monitoring-points/{other_point['id']}/device-bindings",
            headers=headers("owner-a"),
            json={"device_id": original["id"], "expected_version": 1},
        ).status_code
        == 409
    )
    foreign = service.provision_local_device(
        Principal("owner-b", Role.OWNER), "Foreign", uuid4().hex
    )
    assert (
        client.post(
            f"/api/v1/monitoring-points/{point['id']}/device-bindings",
            headers=headers("owner-a"),
            json={"device_id": foreign["id"], "expected_version": point["version"]},
        ).status_code
        == 404
    )
    replacement = service.provision_local_device(
        Principal("owner-a", Role.OWNER), "Replacement", uuid4().hex
    )
    result = create(
        client,
        f"monitoring-points/{point['id']}/device-bindings",
        {"device_id": replacement["id"], "expected_version": point["version"]},
    )
    history = client.get(
        f"/api/v1/monitoring-points/{point['id']}/device-bindings", headers=headers("owner-a")
    ).json()["items"]
    assert len(history) == 2 and {h["status"] for h in history} == {"ACTIVE", "ENDED"}
    assert result["id"] == point["id"] and replacement["control_capable"] is False
    assert repo.records["devices", original["id"]]["active_binding_id"] is None


def test_pagination_is_owned_and_mutations_leave_atomic_audit(system):
    repo, client, service = system
    for n in range(5):
        create(client, "properties", {"name": f"Home {n}"})
    create(client, "properties", {"name": "Foreign"}, "owner-b")
    ids = []
    cursor = None
    while True:
        params = {"limit": 2}
        if cursor:
            params["cursor"] = cursor
        page = client.get("/api/v1/properties", headers=headers("owner-a"), params=params).json()
        ids += [x["id"] for x in page["items"]]
        cursor = page["next_cursor"]
        if not cursor:
            break
    assert len(set(ids)) == 5
    assert len([v for (c, k), v in repo.records.items() if c == "auditEvents"]) == 6
    before = dict(repo.records)
    with pytest.raises(AppError):
        service.edit(Principal("owner-b", Role.OWNER), "property", ids[0], {"name": "No"}, 1)
    assert repo.records == before


def test_unit_scope_does_not_imply_point_or_other_tenant_access(system):
    _, client, service = system
    prop, unit, point, device = setup_scope(client, service)
    _, request = join(client, prop)
    create(client, f"join-requests/{request['id']}/approve", {"unit_ids": [unit["id"]]})
    assert client.get(f"/api/v1/units/{unit['id']}", headers=headers("tenant-a")).status_code == 200
    for path in [
        f"monitoring-points/{point['id']}",
        f"devices/{device['id']}",
        f"units/{unit['id']}/tenancies",
    ]:
        assert client.get("/api/v1/" + path, headers=headers("tenant-a")).status_code in {403, 404}
    points = client.get(
        f"/api/v1/properties/{prop['id']}/monitoring-points", headers=headers("tenant-a")
    ).json()
    assert points["items"] == []


def test_invalid_scope_decision_is_atomic_and_conflicting_replay_is_rejected(system):
    repo, client, service = system
    prop, unit, point, _ = setup_scope(client, service)
    foreign_prop = create(client, "properties", {"name": "Another property"}, "owner-b")
    foreign_unit = create(
        client, f"properties/{foreign_prop['id']}/units", {"name": "Other"}, "owner-b"
    )
    _, request = join(client, prop)
    invalid = client.post(
        f"/api/v1/join-requests/{request['id']}/approve",
        headers=headers("owner-a"),
        json={"unit_ids": [foreign_unit["id"]]},
    )
    assert invalid.status_code == 422
    assert repo.records["joinRequests", request["id"]]["status"] == "PENDING"
    assert not any(c == "tenancies" for c, _ in repo.records)
    lease = create(client, f"join-requests/{request['id']}/approve", {"unit_ids": [unit["id"]]})
    conflict = client.post(
        f"/api/v1/join-requests/{request['id']}/approve",
        headers=headers("owner-a"),
        json={"monitoring_point_ids": [point["id"]]},
    )
    assert conflict.status_code == 409
    assert (
        client.post(
            f"/api/v1/tenancies/{lease['id']}/end",
            headers=headers("tenant-a"),
            json={"expected_version": 1},
        ).status_code
        == 403
    )
    create(client, f"tenancies/{lease['id']}/end", {"expected_version": 1})
    assert (
        client.post(
            f"/api/v1/join-requests/{request['id']}/approve",
            headers=headers("owner-a"),
            json={"unit_ids": [unit["id"]]},
        ).status_code
        == 409
    )


def test_firestore_adapter_fails_closed_if_emulator_host_changes(monkeypatch):
    from eazy.management.firestore import FirestoreManagementRepository

    repository = FirestoreManagementRepository(Settings(_env_file=None, EAZY_ENV="test"))
    try:
        monkeypatch.setenv("FIRESTORE_EMULATOR_HOST", "cloud.example:443")
        with pytest.raises(AppError) as error:
            repository.run(lambda tx: tx.get("properties", uuid4().hex))
        assert error.value.status == 503
        assert error.value.code == "EMULATOR_CONFIGURATION_CHANGED"
    finally:
        repository.close()


def test_service_creation_cannot_override_server_ownership_or_financial_fields(system):
    _, _, service = system
    p = Principal("owner-a", Role.OWNER)
    for injected in ({"owner_uid": "owner-b"}, {"balance": 1000}):
        with pytest.raises(AppError) as error:
            service.create_property(p, {"name": "Unsafe", **injected})
        assert error.value.status == 422
    prop = service.create_property(p, {"name": "Safe", "address": "", "description": ""})
    with pytest.raises(AppError):
        service.create_child(p, prop["id"], "unit", {"name": "Unsafe", "owner_uid": "owner-b"})
