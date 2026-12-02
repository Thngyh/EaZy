"""Actual service regressions for committed writes with a lost commit acknowledgement.

The Firestore retry decorator is genuine; transport and state are synthetic.
This differs from dropping a successful HTTP response: the API must expose503,
not internally replay an uncertain commit. Only an explicit client retry follows.
"""

from copy import deepcopy

import pytest
from backend.tests.test_binding_retry_safety import unbound
from backend.tests.test_firestore_retry import Client, Transaction, repository
from backend.tests.test_wallets import body, finance  # noqa: F401
from google.api_core.exceptions import ServiceUnavailable

from eazy.domain import AppError
from eazy.management.service import ManagementService
from eazy.wallets.service import WalletService


class LostCommitAcknowledgement(Transaction):
    def _commit(self):
        wrote_domain_effect = any(
            collection in {"ledgerTransactions", "deviceBindings"}
            for _, collection, _, _ in self.writes
        )
        super()._commit()
        if self.client.lose_ack and wrote_domain_effect:
            self.client.lose_ack = False
            raise ServiceUnavailable("Injected acknowledgement loss AFTER atomic commit")


class AmbiguousClient(Client):
    def __init__(self, records):
        super().__init__(records)
        self.lose_ack = True

    def transaction(self, max_attempts):
        self.budgets.append(max_attempts)
        return LostCommitAcknowledgement(self, max_attempts)


@pytest.mark.parametrize("operation", ["approval", "transfer"])
def test_committed_wallet_503_is_not_internally_replayed_and_explicit_same_key_is_safe(
    monkeypatch,
    finance,  # noqa: F811
    operation,
):
    original, memory, _, _, tenant, admin, home, _ = finance
    personal = original.personal(tenant)
    request = original.topup(tenant, body(personal))
    decision = {"idempotency_key": "ambiguous_commit_decision_01"}
    if operation == "transfer":
        original.decide(admin, request["id"], True, decision, lambda _: tenant.role)
    client = AmbiguousClient(memory.records)
    service = WalletService(repository(monkeypatch, client), original.settings, original.clock)
    pauses = []
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)
    payload = body(home, "80", "ambiguous_commit_transfer_01")

    def act():
        return (
            service.decide(admin, request["id"], True, decision, lambda _: tenant.role)
            if operation == "approval"
            else service.transfer(tenant, payload)
        )

    with pytest.raises(AppError) as failed:
        act()
    assert failed.value.code == "DATABASE_UNAVAILABLE"
    assert failed.value.status == 503 and failed.value.retryable is True
    transactions_per_call = 2 if operation == "approval" else 1
    assert client.commits == transactions_per_call
    assert client.budgets == [5] * transactions_per_call and not pauses
    committed = deepcopy(client.records)
    ledgers = [v for (c, _), v in committed.items() if c == "ledgerTransactions"]
    assert len(ledgers) == (1 if operation == "approval" else 2)
    target = next(
        v for v in ledgers if v["amount_sen"] == (10000 if operation == "approval" else 8000)
    )
    for _ in range(2):
        replay = act()
        assert replay["status"] == "posted" and replay["transaction_id"] == target["id"]
        assert client.records == committed
    assert all(sum(e["delta_sen"] for e in row["entries"]) == 0 for row in ledgers)
    assert client.records["wallets", personal["id"]]["available_sen"] == (
        10000 if operation == "approval" else 2000
    )
    assert client.records["wallets", home["id"]]["available_sen"] == (
        0 if operation == "approval" else 8000
    )
    assert client.budgets == [5] * (transactions_per_call * 3) and not pauses


def test_committed_binding_503_requires_cas_reconciliation_without_duplicate_assignment(
    monkeypatch,
):
    rig = unbound()
    client = AmbiguousClient(rig.repo.records)
    original_device_version = client.records["devices", rig.device["id"]]["version"]
    management = ManagementService(repository(monkeypatch, client))
    pauses = []
    monkeypatch.setattr("eazy.management.contention.sleep", pauses.append)

    def assign():
        return management.bind_device(
            rig.owner, rig.point["id"], rig.device["id"], rig.point["version"]
        )

    with pytest.raises(AppError) as failed:
        assign()
    assert failed.value.status == 503 and failed.value.retryable is True
    assert client.commits == 1 and client.budgets == [5] and not pauses
    committed = deepcopy(client.records)
    point = committed["monitoringPoints", rig.point["id"]]
    device = committed["devices", rig.device["id"]]
    active = [
        v for (c, _), v in committed.items() if c == "deviceBindings" and v["status"] == "ACTIVE"
    ]
    assert (
        len(active) == 1
        and point["active_binding_id"] == device["active_binding_id"] == active[0]["id"]
    )
    assert point["version"] == rig.point["version"] + 1
    assert device["version"] == original_device_version + 1
    for _ in range(2):
        with pytest.raises(AppError) as conflict:
            assign()
        assert conflict.value.status == 409
        assert client.records == committed
    assert client.budgets == [5, 5, 5] and client.commits == 1 and not pauses
