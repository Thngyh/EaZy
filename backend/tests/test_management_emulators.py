"""Stage 2 integration: real Firebase identities and persistent Firestore transactions."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from backend.tests.management_support import seed_legacy_scope
from fastapi.testclient import TestClient
from firebase_admin import auth

from eazy.config import Settings
from eazy.domain import Principal, Role
from eazy.firebase_identity import FirebaseIdentityAdapter
from eazy.main import create_app
from eazy.management.firestore import FirestoreManagementRepository
from eazy.management.service import ManagementService

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


class RedactedHeaders(dict):
    """Prevent pytest fixture representations from exposing emulator ID tokens."""

    def __repr__(self):
        return "<Firebase authorization headers redacted>"


@pytest.fixture
def live():
    config = Settings(_env_file=None, EAZY_ENV="test")
    identity = FirebaseIdentityAdapter(config)
    repository = FirestoreManagementRepository(config)
    credentials = {}
    try:
        for label, role in (("owner", "OWNER"), ("other", "OWNER"), ("tenant", "TENANT")):
            uid, password = uuid4().hex, uuid4().hex
            auth.create_user(
                uid=uid,
                email=uid + "@eazy.test",
                password=password,
                email_verified=True,
                app=identity.app,
            )
            auth.set_custom_user_claims(uid, {"eazy_role": role}, app=identity.app)
            result = httpx.post(
                f"http://{config.auth_host}/identitytoolkit.googleapis.com/v1/accounts:signInWithPassword",
                params={"key": "demo-api-key"},
                json={"email": uid + "@eazy.test", "password": password, "returnSecureToken": True},
                timeout=10,
            )
            assert result.status_code == 200
            credentials[label] = (
                uid,
                RedactedHeaders({"Authorization": "Bearer " + result.json()["idToken"]}),
            )
        with TestClient(create_app(config, management_repository=repository)) as client:
            yield client, repository, credentials
    finally:
        for uid, _ in credentials.values():
            auth.delete_user(uid, app=identity.app)
        repository.close()
        identity.close()


def test_persistent_workflow_and_immediate_revocation(live):
    client, repository, actors = live
    owner, other, tenant = (actors[key][1] for key in ("owner", "other", "tenant"))

    def post(path, data, headers=owner):
        uid = next(uid for uid, h in actors.values() if h == headers)
        legacy = seed_legacy_scope(repository, Principal(uid, Role.OWNER), path, data)
        if legacy is not None:
            return legacy
        response = client.post("/api/v1/" + path, json=data, headers=headers)
        assert response.status_code in {200, 201}, response.text
        return response.json()

    prop = post("properties", {"name": "Persistent property"})
    pid = prop["id"]
    unit = post(f"properties/{pid}/units", {"name": "Shared unit"})
    point = post(
        f"properties/{pid}/monitoring-points", {"name": "Free text", "prepaid_enabled": True}
    )
    hidden = post(f"properties/{pid}/monitoring-points", {"name": "Private"})
    device = ManagementService(repository).provision_local_device(
        Principal(actors["owner"][0], Role.OWNER), "Logical identity", uuid4().hex
    )
    post(
        f"monitoring-points/{point['id']}/device-bindings",
        {
            "device_id": device["id"],
            "expected_version": 1,
        },
    )
    invitation = post(f"properties/{pid}/join-codes", {})
    request = post("join-requests", {"code": invitation["code"]}, tenant)
    assert request["status"] == "PENDING"
    assert client.get(f"/api/v1/properties/{pid}", headers=tenant).status_code == 404
    assert client.get(f"/api/v1/properties/{pid}", headers=other).status_code == 404
    assert (
        client.patch(
            f"/api/v1/units/{unit['id']}",
            headers=other,
            json={"name": "Stolen", "expected_version": 1},
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/join-requests/{request['id']}/approve", headers=other, json={}
        ).status_code
        == 404
    )
    scopes = {"unit_ids": [unit["id"]], "monitoring_point_ids": [point["id"]]}
    lease = post(f"join-requests/{request['id']}/approve", scopes)
    protected = [
        f"properties/{pid}",
        f"properties/{pid}/units",
        f"units/{unit['id']}",
        f"properties/{pid}/monitoring-points",
        f"monitoring-points/{point['id']}",
        f"monitoring-points/{point['id']}/device-bindings",
        f"devices/{device['id']}",
        f"tenancies/{lease['id']}",
    ]
    for path in protected:
        assert client.get("/api/v1/" + path, headers=tenant).status_code == 200
    assert (
        client.get(f"/api/v1/monitoring-points/{hidden['id']}", headers=tenant).status_code == 404
    )
    assert client.get(f"/api/v1/units/{unit['id']}/tenancies", headers=tenant).status_code == 403
    assert (
        client.get(f"/api/v1/units/{unit['id']}/tenancies", headers=owner).json()["items"][0]["id"]
        == lease["id"]
    )
    assert (
        client.patch(
            f"/api/v1/properties/{pid}",
            headers=owner,
            json={"name": "x", "balance": 500, "expected_version": 1},
        ).status_code
        == 422
    )
    post(f"tenancies/{lease['id']}/end", {"expected_version": 1, "reason": "Test ended"})
    # Reuse exactly the same Firebase token. No token refresh or client navigation is involved.
    for path in protected:
        assert client.get("/api/v1/" + path, headers=tenant).status_code == 404
    assert client.get("/api/v1/properties", headers=tenant).json()["items"] == []
    assert client.get(f"/api/v1/tenancies/{lease['id']}", headers=owner).json()["status"] == "ENDED"
    stored = repository.client.collection("properties").document(pid).get().to_dict()
    assert stored["name"] == "Persistent property"
    assert (
        repository.client.collection("joinCodes")
        .document(invitation["id"])
        .get()
        .to_dict()
        .get("code")
        is None
    )
    assert list(
        repository.client.collection("auditEvents").where("property_id", "==", pid).stream()
    )
    assert not list(repository.client.collection("homeWallets").stream())


def test_real_firestore_concurrent_approval_edits_and_assignment(live):
    client, repository, actors = live
    owner_uid, owner = actors["owner"]
    tenant = actors["tenant"][1]
    service = ManagementService(repository)
    p = Principal(owner_uid, Role.OWNER)
    prop = service.create_property(p, {"name": "Race", "address": "", "description": ""})
    invitation = service.create_invite(p, prop["id"], 24)
    request = client.post(
        "/api/v1/join-requests", headers=tenant, json={"code": invitation["code"]}
    ).json()
    with ThreadPoolExecutor(max_workers=2) as pool:
        approvals = list(
            pool.map(
                lambda _: client.post(
                    f"/api/v1/join-requests/{request['id']}/approve", headers=owner, json={}
                ),
                range(2),
            )
        )
    assert [r.status_code for r in approvals] == [200, 200]
    assert approvals[0].json()["id"] == approvals[1].json()["id"]
    leases = list(
        repository.client.collection("tenancies").where("property_id", "==", prop["id"]).stream()
    )
    assert len(leases) == 1
    with ThreadPoolExecutor(max_workers=2) as pool:
        edits = list(
            pool.map(
                lambda name: client.patch(
                    f"/api/v1/properties/{prop['id']}",
                    headers=owner,
                    json={"name": name, "expected_version": 1},
                ),
                ("First", "Second"),
            )
        )
    assert sorted(r.status_code for r in edits) == [200, 409]
    device = service.provision_local_device(p, "Race device", uuid4().hex)
    points = [
        service.create_child(
            p,
            prop["id"],
            "monitoring_point",
            {
                "name": f"Point {i}",
                "description": "",
                "unit_id": None,
                "prepaid_enabled": False,
            },
        )
        for i in range(2)
    ]
    with ThreadPoolExecutor(max_workers=2) as pool:
        assignments = list(
            pool.map(
                lambda point: client.post(
                    f"/api/v1/monitoring-points/{point['id']}/device-bindings",
                    headers=owner,
                    json={"device_id": device["id"], "expected_version": 1},
                ),
                points,
            )
        )
    assert sorted(r.status_code for r in assignments) == [200, 409]
    bindings = list(
        repository.client.collection("deviceBindings")
        .where("device_id", "==", device["id"])
        .stream()
    )
    assert len(bindings) == 1 and bindings[0].to_dict()["status"] == "ACTIVE"
    assert service.read(p, "device", device["id"])["active_binding_id"] == bindings[0].id


def test_operator_device_fixture_is_idempotent_and_rejects_tenant(live):
    _, repository, actors = live
    script = Path(__file__).resolve().parents[1] / "scripts" / "seed_devices.py"
    command = [
        sys.executable,
        str(script),
        "--owner-uid",
        actors["owner"][0],
        "--name",
        "Operator test identity",
    ]
    for _ in range(2):
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        assert result.returncode == 0, "Local device provisioning failed"
    documents = list(
        repository.client.collection("devices")
        .where("owner_uid", "==", actors["owner"][0])
        .stream()
    )
    assert len(documents) == 1
    assert documents[0].to_dict()["control_capable"] is False
    denied = subprocess.run(
        [
            sys.executable,
            str(script),
            "--owner-uid",
            actors["tenant"][0],
            "--name",
            "Denied identity",
        ],
        capture_output=True,
        timeout=30,
    )
    assert denied.returncode != 0
    assert not list(
        repository.client.collection("devices")
        .where("owner_uid", "==", actors["tenant"][0])
        .stream()
    )
