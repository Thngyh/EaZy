"""Real ASGI routes, strict bodies, scoped inbox and synthetic-only demo sources."""

from uuid import uuid4

from test_analysis_api import api  # noqa: F401

from eazy.demonstrations.service import ControlDemonstrations
from eazy.domain import Principal, Role

OWNER = {"Authorization": "Bearer owner-a"}
TENANT = {"Authorization": "Bearer tenant-a"}


def enable_demo(client, rig):
    client.app.state.settings = client.app.state.settings.model_copy(
        update={"control_demo_enabled": True}
    )
    client.app.state.control_demonstrations = ControlDemonstrations(rig.repo)
    endpoint = f"/api/v1/monitoring-points/{rig.point['id']}/demonstrations/control"
    value = client.post(
        endpoint,
        headers=OWNER,
        json={"confirmed": True, "scenario": "POSITIVE_CREDIT", "operation_key": uuid4().hex},
    )
    assert value.status_code == 200
    response = client.post(
        endpoint + "/actions",
        headers=OWNER,
        json={
            "session_id": value.json()["session_id"],
            "operation_key": uuid4().hex,
            "action": "OWNER_STOP",
            "confirmed": True,
        },
    )
    assert response.status_code == 200


def test_synthetic_demo_event_persists_once_then_read_and_mock_delivery_are_idempotent(api):  # noqa: F811
    client, rig, analysis = api
    enable_demo(client, rig)
    base = analysis.removesuffix("/analysis") + "/notifications"
    for iteration in range(2):
        made = client.post(base + "/refresh", headers=OWNER, json={"source": "CONTROL_DEMO"})
        assert made.status_code == 200
        assert len(made.json()["created"]) == (1 if iteration == 0 else 0)
    rows = client.get(base, headers=OWNER).json()
    assert rows["external_delivery"] is False and len(rows["items"]) == 1
    row = rows["items"][0]
    assert row["category"] == "SYNTHETIC_DEMONSTRATION" and row["channel"] == "MOCK_ONLY"
    assert "recipient_uid" not in row and "lease_token" not in row
    assert client.post(base + "/" + row["id"] + "/read", headers=OWNER, json={}).status_code == 200
    delivered = client.post(base + "/" + row["id"] + "/deliver-mock", headers=OWNER, json={})
    assert (
        delivered.status_code == 200
        and delivered.json()["delivery_status"] == "SIMULATED_DELIVERED"
    )
    assert (
        client.post(base + "/" + row["id"] + "/deliver-mock", headers=OWNER, json={}).json()
        == delivered.json()
    )
    assert client.get(base).status_code == 401
    assert client.get(base, headers=TENANT).status_code == 404


def test_inbox_rejects_fcm_recipients_tokens_payloads_and_unsupported_sources(api):  # noqa: F811
    client, _, analysis = api
    base = analysis.removesuffix("/analysis") + "/notifications"
    for body in [
        {"source": "FCM"},
        {"source": "RULE_ALERTS", "recipient_uid": "tenant-a"},
        {"source": "RULE_ALERTS", "fcm_token": "fake-do-not-send"},
        {"source": "RULE_ALERTS", "message": "client supplied"},
        {"source": "RULE_ALERTS", "cursor": "../other"},
    ]:
        assert client.post(base + "/refresh", headers=OWNER, json=body).status_code == 422
    for method, suffix in [("read", "/read"), ("deliver-mock", "/deliver-mock")]:
        response = client.post(
            base + "/" + "a" * 64 + suffix, headers=OWNER, json={"channel": "FCM"}
        )
        assert response.status_code == 422, method
    for query in ["limit=0", "limit=51", "cursor=invalid"]:
        assert client.get(base + "?" + query, headers=OWNER).status_code == 422


def test_notification_scope_revoked_with_same_token_cannot_read_or_mutate_previous_inbox(api):  # noqa: F811
    client, rig, analysis = api
    enable_demo(client, rig)
    tenant = Principal("tenant-a", Role.TENANT)
    invite = rig.management.create_invite(rig.owner, rig.property["id"], 24)
    join = rig.management.submit_join(tenant, invite["code"])
    lease = rig.management.decide_join(rig.owner, join["id"], True, [], [rig.point["id"]])
    base = analysis.removesuffix("/analysis") + "/notifications"
    created = client.post(base + "/refresh", headers=TENANT, json={"source": "CONTROL_DEMO"})
    assert created.status_code == 200
    identifier = created.json()["created"][0]
    rig.management.end_tenancy(rig.owner, lease["id"], 1, "Synthetic revocation")
    assert client.get(base, headers=TENANT).status_code == 404
    for suffix in ["read", "deliver-mock"]:
        assert (
            client.post(base + "/" + identifier + "/" + suffix, headers=TENANT, json={}).status_code
            == 404
        )
    assert (
        client.post(base + "/refresh", headers=TENANT, json={"source": "CONTROL_DEMO"}).status_code
        == 404
    )
    assert client.get("/api/v1/me", headers=TENANT).status_code == 200
