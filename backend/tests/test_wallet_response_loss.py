"""Injected client response loss; real SDK retry decorator, synthetic Firestore I/O.

Separate from natural emulator-contention evidence. The server completes normally;
only the test client discards the first successful response before retrying.
"""

import httpx
import pytest
from backend.tests.management_support import FixtureIdentity
from backend.tests.test_firestore_retry import Client, repository
from backend.tests.test_wallets import body, finance  # noqa: F401
from fastapi.testclient import TestClient

from eazy.main import create_app
from eazy.wallets.service import WalletService


@pytest.mark.parametrize("operation", ["approval", "transfer"])
def test_lost_success_response_replay_preserves_exactly_once_posting(
    monkeypatch,
    finance,  # noqa: F811
    operation,
):
    original, memory, _, _, tenant, admin, home, _ = finance
    personal = original.personal(tenant)
    request = original.topup(tenant, body(personal))
    transport = Client(memory.records)
    repo = repository(monkeypatch, transport)
    service = WalletService(repo, original.settings)
    identity = FixtureIdentity()
    approval = {"idempotency_key": "lost_response_approval_01"}
    if operation == "transfer":
        service.decide(admin, request["id"], True, approval, lambda uid: tenant.role)
    path = (
        f"/api/v1/admin/topup-requests/{request['id']}/approve"
        if operation == "approval"
        else "/api/v1/wallets/transfers"
    )
    payload = approval if operation == "approval" else body(home, "80", "lost_response_transfer_01")
    headers = {"Authorization": "Bearer " + (admin.uid if operation == "approval" else tenant.uid)}
    app = create_app(
        original.settings, verifier=identity, identities=identity, management_repository=repo
    )
    with TestClient(app) as client:
        first_transaction = None

        def lose_response():
            nonlocal first_transaction
            response = client.post(path, json=payload, headers=headers)
            assert response.status_code == 200
            first_transaction = response.json()["transaction_id"]
            raise httpx.ReadError(
                "Injected client-side response loss after server success", request=response.request
            )

        with pytest.raises(httpx.ReadError):
            lose_response()
        committed = {
            k: v
            for k, v in transport.records.items()
            if k[0]
            in {
                "wallets",
                "ledgerTransactions",
                "walletTransactions",
                "financialDecisions",
                "financialAuditEvents",
            }
        }
        replay = client.post(path, json=payload, headers=headers)
        assert replay.status_code == 200
        assert replay.json()["transaction_id"] == first_transaction
        assert committed == {
            k: v
            for k, v in transport.records.items()
            if k[0]
            in {
                "wallets",
                "ledgerTransactions",
                "walletTransactions",
                "financialDecisions",
                "financialAuditEvents",
            }
        }
    ledgers = [
        v for (collection, _), v in transport.records.items() if collection == "ledgerTransactions"
    ]
    assert len(ledgers) == (1 if operation == "approval" else 2)
    assert all(sum(e["delta_sen"] for e in row["entries"]) == 0 for row in ledgers)
    assert transport.records["wallets", personal["id"]]["available_sen"] == (
        10000 if operation == "approval" else 2000
    )
    assert transport.records["wallets", home["id"]]["available_sen"] == (
        0 if operation == "approval" else 8000
    )
    assert all(1 <= budget <= 5 for budget in transport.budgets)
