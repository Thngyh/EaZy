"""Actual service callbacks, real SDK retry decorator, injected transport aborts.

Separate from natural samples; no change to the original assertions or SDK budget.
"""

from copy import deepcopy
from datetime import UTC, datetime

import pytest
from backend.tests.test_firestore_retry import Client, repository
from google.api_core.exceptions import Aborted, ServiceUnavailable
from management_support import MemoryRepository, QueryTransport

from eazy.domain import AppError, Principal, Role
from eazy.management.service import ManagementService
from eazy.pricing.service import PricingService


def pending():
    memory = MemoryRepository()
    owner, tenant = Principal("owner-a", Role.OWNER), Principal("tenant-a", Role.TENANT)
    service = ManagementService(memory)
    prop = service.create_property(owner, {"name": "Retry scope", "address": "", "description": ""})
    point = service.create_child(
        owner,
        prop["id"],
        "monitoring_point",
        {"name": "Point", "unit_id": None, "prepaid_enabled": False},
    )
    invite = service.create_invite(owner, prop["id"], 24)
    request = service.submit_join(tenant, invite["code"])
    return memory, owner, tenant, prop, point, request


def operation(kind, repo, owner, point, request):
    if kind == "join":
        return lambda: ManagementService(repo).decide_join(owner, request["id"], True, [], [])
    if kind == "property":
        return lambda: ManagementService(repo).edit(
            owner, "property", point["property_id"], {"name": "Changed"}, 1
        )
    return lambda: PricingService(repo, lambda: datetime(2026, 11, 30, tzinfo=UTC)).configure(
        owner,
        point["id"],
        {
            "mode": "CUSTOM_FIXED_RATE",
            "rate_rm_per_kwh": "0.50",
            "effective_month": "2026-12",
            "expected_version": 0,
        },
    )


@pytest.mark.parametrize("kind", ["join", "pricing", "property"])
@pytest.mark.parametrize("phase", ["read", "commit", "mixed"])
def test_actual_callbacks_pace_before_read_and_commit_only_once(monkeypatch, kind, phase):
    memory, owner, _, _, point, request = pending()
    client, pauses, seen = Client(memory.records), [], set()
    original = client.collection
    client.collection = lambda name: QueryTransport(client, name, original(name).document)
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)

    def first_read(document, transaction):
        if transaction._id in seen:
            return
        seen.add(transaction._id)
        assert len(pauses) == len(seen) - 1
        if len(seen) < 5:
            if phase == "read" or (phase == "mixed" and len(seen) % 2):
                raise Aborted("Injected read abort")
            client.commit_errors.append(Aborted("Injected commit abort"))

    client.read_hook = first_read
    run = operation(kind, repository(monkeypatch, client), owner, point, request)
    result = run()
    assert len(seen) == 5 and len(pauses) == 4 and sum(pauses) <= 0.75
    assert all(1 <= n <= 5 for n in client.budgets)
    collection = {"join": "tenancies", "pricing": "rateVersions", "property": "properties"}[kind]
    assert len([key for key in client.records if key[0] == collection]) == 1
    if kind == "join":
        assert result["status"] == "ACTIVE"
    else:
        assert result["version"] == (2 if kind == "property" else 1)
    assert not [
        key
        for key in client.records
        if key[0] in {"wallets", "ledgerTransactions", "walletOperations"}
    ]


@pytest.mark.parametrize("kind", ["join", "pricing", "property"])
def test_exhaustion_still_returns_503_with_entire_database_unchanged(monkeypatch, kind):
    memory, owner, _, _, point, request = pending()
    client, pauses = Client(memory.records), []
    original = client.collection
    client.collection = lambda name: QueryTransport(client, name, original(name).document)
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)

    def abort(document, transaction):
        raise Aborted("Injected exhausted read")

    client.read_hook = abort
    before = deepcopy(client.records)
    with pytest.raises(AppError) as failed:
        operation(kind, repository(monkeypatch, client), owner, point, request)()
    assert failed.value.status == 503 and failed.value.retryable
    assert client.records == before and client.budgets == [5, 4, 3, 2, 1]
    assert len(pauses) == 4 and client.commits == 0


@pytest.mark.parametrize("kind", ["join", "pricing", "property"])
def test_scope_revocation_during_retry_cannot_publish_decision_or_rate(monkeypatch, kind):
    memory, owner, _, prop, point, request = pending()
    client, changed = Client(memory.records), []
    monkeypatch.setattr("eazy.management.contention.sleep", lambda _: None)

    def revoke(document, transaction):
        if document.collection == "properties" and not changed:
            changed.append(True)
            client.records["properties", prop["id"]]["owner_uid"] = "owner-b"
            client.version += 1
            raise Aborted("Injected concurrent revocation")

    client.read_hook = revoke
    expected = deepcopy(client.records)
    expected["properties", prop["id"]]["owner_uid"] = "owner-b"
    with pytest.raises(AppError) as failed:
        operation(kind, repository(monkeypatch, client), owner, point, request)()
    assert failed.value.status == 404
    assert client.records == expected and client.budgets == [5, 4] and client.commits == 0


@pytest.mark.parametrize("kind", ["join", "pricing", "property"])
def test_uncertain_commit_is_not_retried_or_hidden(monkeypatch, kind):
    memory, owner, _, _, point, request = pending()
    client, pauses = Client(memory.records), []
    original = client.collection
    client.collection = lambda name: QueryTransport(client, name, original(name).document)
    client.commit_errors.append(ServiceUnavailable("Injected uncertain commit"))
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)
    before = deepcopy(client.records)
    with pytest.raises(AppError) as failed:
        operation(kind, repository(monkeypatch, client), owner, point, request)()
    assert failed.value.status == 503 and client.commits == 1 and client.budgets == [5]
    assert not pauses and client.records == before


@pytest.mark.parametrize("kind", ["join", "pricing", "property"])
def test_tenant_is_denied_before_transaction_or_pacing(monkeypatch, kind):
    memory, _, tenant, _, point, request = pending()
    client, pauses = Client(memory.records), []
    original = client.collection
    client.collection = lambda name: QueryTransport(client, name, original(name).document)
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)
    before = deepcopy(client.records)
    with pytest.raises(AppError) as failed:
        operation(kind, repository(monkeypatch, client), tenant, point, request)()
    assert failed.value.status == 403 and not pauses and not client.budgets
    assert client.records == before
