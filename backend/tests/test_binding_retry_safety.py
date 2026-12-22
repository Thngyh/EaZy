"""Injected lifecycle/authorization changes with real SDK retry decorator, synthetic I/O."""

from copy import deepcopy

import pytest
from backend.tests.test_firestore_retry import Client, repository
from google.api_core.exceptions import Aborted
from management_support import MemoryRepository
from telemetry_support import MemoryProjection, Rig

from eazy.domain import AppError, Principal, Role
from eazy.management.service import ManagementService


def unbound():
    rig = Rig(MemoryRepository(), MemoryProjection())
    rig.point = rig.management.bind_device(rig.owner, rig.point["id"], None, rig.point["version"])
    return rig


def test_exhausted_assignment_preserves_entire_precleanup_database(monkeypatch):
    rig = unbound()
    client = Client(rig.repo.records)
    client.commit_errors.extend(Aborted("Injected commit conflict") for _ in range(5))
    pauses = []
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)
    service = ManagementService(repository(monkeypatch, client))
    before = deepcopy(client.records)
    with pytest.raises(AppError) as failed:
        service.bind_device(rig.owner, rig.point["id"], rig.device["id"], rig.point["version"])
    assert failed.value.status == 503 and failed.value.retryable is True
    assert client.records == before
    assert len(pauses) == 4 and client.commits == 5 and client.budgets == [5]


def test_owner_scope_revocation_on_retry_is_reread_before_assignment(monkeypatch):
    rig = unbound()
    client = Client(rig.repo.records)
    changes = []
    monkeypatch.setattr("eazy.management.contention.sleep", lambda _: None)

    def revoke(document, transaction):
        if document.collection == "properties" and not changes:
            changes.append(True)
            client.records["properties", rig.property["id"]]["owner_uid"] = "owner-b"
            client.version += 1
            raise Aborted("Injected concurrent scope revocation")

    client.read_hook = revoke
    before = deepcopy(client.records)
    with pytest.raises(AppError) as failed:
        ManagementService(repository(monkeypatch, client)).bind_device(
            rig.owner, rig.point["id"], rig.device["id"], rig.point["version"]
        )
    assert failed.value.status == 404
    before["properties", rig.property["id"]]["owner_uid"] = "owner-b"
    assert client.records == before and client.budgets == [5, 4]
    assert client.commits == 0


def test_tenant_never_enters_assignment_transaction_or_backoff(monkeypatch):
    rig = unbound()
    client = Client(rig.repo.records)
    pauses = []
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)
    before = deepcopy(client.records)
    with pytest.raises(AppError) as failed:
        ManagementService(repository(monkeypatch, client)).bind_device(
            Principal("tenant-a", Role.TENANT),
            rig.point["id"],
            rig.device["id"],
            rig.point["version"],
        )
    assert failed.value.status == 403
    assert client.records == before and not client.budgets and not pauses
