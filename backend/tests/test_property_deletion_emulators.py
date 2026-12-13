"""Genuine identities/transactions verify that deletion inspection is read-only."""

import pytest
from backend.tools.concurrency_evidence import financial_fingerprint
from test_management_emulators import live  # noqa: F401

from eazy.domain import Principal, Role
from eazy.management.models import PropertyView
from eazy.management.service import ManagementService

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


def test_real_auth_property_deletion_review_never_removes_history(live):  # noqa: F811
    client, repository, actors = live
    owner, other, tenant = [actors[x][1] for x in ["owner", "other", "tenant"]]
    service = ManagementService(repository)
    actor = Principal(actors["owner"][0], Role.OWNER)
    prop = service.create_property(
        actor, {"name": "Retained synthetic property", "address": "", "description": ""}
    )
    prop = PropertyView.model_validate(prop).model_dump()
    prefix = f"/api/v1/properties/{prop['id']}"
    service.create_child(actor, prop["id"], "unit", {"name": "Retained room", "description": ""})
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
