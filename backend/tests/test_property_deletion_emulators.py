"""Genuine identities/transactions verify that deletion inspection is read-only."""

import pytest
from backend.tools.concurrency_evidence import financial_fingerprint
from test_management_emulators import live  # noqa: F401

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


def test_real_auth_property_deletion_review_never_removes_history(live):  # noqa: F811
    client, repository, actors = live
    owner, other, tenant = [actors[x][1] for x in ["owner", "other", "tenant"]]
    result = client.post(
        "/api/v1/properties", json={"name": "Retained synthetic property"}, headers=owner
    )
    assert result.status_code == 201
    prop = result.json()
    prefix = f"/api/v1/properties/{prop['id']}"
    result = client.post(prefix + "/units", json={"name": "Retained room"}, headers=owner)
    assert result.status_code == 201
    before_money = financial_fingerprint(repository)
    before = repository.run(
        lambda tx: {
            c: tx.find(c, {"property_id": prop["id"]}, limit=100)
            for c in ["units", "auditEvents", "monitoringPoints", "tenancies", "deviceBindings"]
        }
    )
    for headers, status in [(owner, 200), (owner, 200), (other, 404), (tenant, 403)]:
        review = client.get(prefix + "/deletion-status", headers=headers)
        assert review.status_code == status
        if status == 200:
            body = review.json()
            assert body["dependencies"]["rooms"] and body["dependencies"]["audit_history"]
            assert body["can_delete"] is False and body["financial_records"] is None
    assert client.delete(prefix, headers=owner).status_code == 405
    assert client.get(prefix, headers=owner).json() == prop
    assert before == repository.run(
        lambda tx: {c: tx.find(c, {"property_id": prop["id"]}, limit=100) for c in before}
    )
    assert financial_fingerprint(repository) == before_money
