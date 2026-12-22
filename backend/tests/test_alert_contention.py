"""Real SDK retry decorator and alert callbacks; injected transport, not hardware."""

from copy import deepcopy

import pytest
from backend.tests.test_firestore_retry import Client, repository
from google.api_core.exceptions import Aborted, ServiceUnavailable
from management_support import MemoryRepository
from telemetry_support import MemoryProjection, Rig
from test_alerts import policy

from eazy.alerts.service import AlertService
from eazy.domain import AppError, Principal, Role


def ready():
    rig = Rig(MemoryRepository(), MemoryProjection())
    service = AlertService(rig.repo, lambda: rig.at)
    service.configure(rig.owner, rig.point["id"], policy("HIGH_POWER"))
    rig.accept(rig.row())
    return rig


@pytest.mark.parametrize("phase", ["read", "commit", "mixed"])
def test_alert_retry_has_one_immutable_event_and_original_budget(monkeypatch, phase):
    rig = ready()
    client, pauses, seen = Client(rig.repo.records), [], set()
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)

    def first_read(document, transaction):
        if transaction._id in seen:
            return
        seen.add(transaction._id)
        assert len(pauses) == len(seen) - 1
        if len(seen) < 5:
            if phase == "read" or (phase == "mixed" and len(seen) % 2):
                raise Aborted("Injected alert read abort")
            client.commit_errors.append(Aborted("Injected alert commit abort"))

    client.read_hook = first_read
    service = AlertService(repository(monkeypatch, client), lambda: rig.at)
    result = service.evaluate(rig.owner, rig.point["id"])
    assert len(result["created"]) == 1 and result["created"][0]["rule"] == "HIGH_POWER"
    assert len(seen) == 5 and len(pauses) == 4 and sum(pauses) <= 0.75
    assert all(1 <= n <= 5 for n in client.budgets)
    original = deepcopy({k: v for k, v in client.records.items() if k[0] == "alertEvents"})
    client.read_hook = None
    assert service.evaluate(rig.owner, rig.point["id"])["created"] == []
    assert {k: v for k, v in client.records.items() if k[0] == "alertEvents"} == original
    assert not [
        k for k in client.records if k[0] in {"wallets", "ledgerTransactions", "walletOperations"}
    ]


def test_exhausted_alert_budget_returns_503_without_partial_event_or_state(monkeypatch):
    rig = ready()
    client, pauses = Client(rig.repo.records), []
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)
    client.commit_errors.extend(Aborted("Injected conflict") for _ in range(5))
    before = deepcopy(client.records)
    with pytest.raises(AppError) as failed:
        AlertService(repository(monkeypatch, client), lambda: rig.at).evaluate(
            rig.owner, rig.point["id"]
        )
    assert failed.value.status == 503 and failed.value.retryable
    assert client.records == before and client.budgets == [5] and client.commits == 5
    assert len(pauses) == 4


def test_alert_scope_revocation_on_retry_cannot_create_evidence(monkeypatch):
    rig = ready()
    client, revoked = Client(rig.repo.records), []
    monkeypatch.setattr("eazy.management.contention.sleep", lambda _: None)

    def revoke(document, transaction):
        if document.collection == "properties" and not revoked:
            revoked.append(True)
            client.records["properties", rig.property["id"]]["owner_uid"] = "owner-b"
            client.version += 1
            raise Aborted("Injected scope revocation")

    client.read_hook = revoke
    expected = deepcopy(client.records)
    expected["properties", rig.property["id"]]["owner_uid"] = "owner-b"
    with pytest.raises(AppError) as failed:
        AlertService(repository(monkeypatch, client), lambda: rig.at).evaluate(
            rig.owner, rig.point["id"]
        )
    assert failed.value.status == 404 and client.commits == 0 and client.budgets == [5, 4]
    assert client.records == expected


def test_uncertain_alert_commit_is_visible_without_extra_retry(monkeypatch):
    rig = ready()
    client, pauses = Client(rig.repo.records), []
    client.commit_errors.append(ServiceUnavailable("Injected uncertain commit"))
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)
    before = deepcopy(client.records)
    with pytest.raises(AppError) as failed:
        AlertService(repository(monkeypatch, client), lambda: rig.at).evaluate(
            rig.owner, rig.point["id"]
        )
    assert failed.value.status == 503 and client.commits == 1 and client.budgets == [5]
    assert not pauses and client.records == before


def test_unjoined_tenant_cannot_evaluate_owner_point(monkeypatch):
    rig = ready()
    client, pauses = Client(rig.repo.records), []
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)
    before = deepcopy(client.records)
    with pytest.raises(AppError) as failed:
        AlertService(repository(monkeypatch, client), lambda: rig.at).evaluate(
            Principal("unjoined", Role.TENANT), rig.point["id"]
        )
    assert failed.value.status == 404 and not pauses and client.commits == 0
    assert client.records == before
