"""Deletion has no approved lifecycle contract: inspect, never destroy evidence."""

from copy import deepcopy
from uuid import uuid4

import pytest
from test_management import create, headers, setup_scope, system  # noqa: F401


@pytest.mark.parametrize("actor, status", [("owner-a", 200), ("owner-b", 404), ("tenant-a", 403)])
def test_property_deletion_status_preserves_owner_scope_and_every_record(
    system,  # noqa: F811
    actor,
    status,
):
    repo, client, _ = system
    prop = create(client, "properties", {"name": "Retained empty property"})
    before = deepcopy(repo.records)
    for _ in range(2):
        response = client.get(
            f"/api/v1/properties/{prop['id']}/deletion-status", headers=headers(actor)
        )
        assert response.status_code == status
        if status == 200:
            data = response.json()
            assert data["can_delete"] is False and data["financial_records"] is None
            assert data["dependencies"]["audit_history"] is True
            assert not data["dependencies"]["rooms"]
            assert data["property_version"] == prop["version"]
        assert repo.records == before
    # There is deliberately no destructive route, including the empty-property case.
    response = client.delete(f"/api/v1/properties/{prop['id']}", headers=headers(actor))
    assert response.status_code == 405
    assert repo.records == before


def test_deletion_review_reports_related_history_and_cannot_cascade_or_clear_finance(system):  # noqa: F811
    repo, client, management = system
    prop, _, _, _ = setup_scope(client, management)
    for collection in ["wallets", "tenancies", "joinRequests", "joinCodes"]:
        key = uuid4().hex
        repo.records[collection, key] = {
            "id": key,
            "property_id": prop["id"],
            "status": "ACTIVE",
            "evidence": "retained",
        }
    before = deepcopy(repo.records)
    response = client.get(
        f"/api/v1/properties/{prop['id']}/deletion-status", headers=headers("owner-a")
    )
    assert response.status_code == 200
    data = response.json()
    assert all(data["dependencies"].values())
    assert data["financial_records"] is True and data["can_delete"] is False
    assert repo.records == before


def test_deletion_review_missing_identity_and_missing_resource_do_not_leak(system):  # noqa: F811
    repo, client, _ = system
    before = deepcopy(repo.records)
    path = f"/api/v1/properties/{uuid4().hex}/deletion-status"
    assert client.get(path).status_code == 401
    assert client.get(path, headers=headers("owner-a")).status_code == 404
    assert repo.records == before
