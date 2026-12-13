"""Real Firebase Auth and Firestore financial integration/concurrency tests."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx
import pytest
from backend.tests.management_support import seed_legacy_scope
from backend.tests.test_management_emulators import live  # noqa: F401

from eazy.config import Settings
from eazy.domain import AppError, Principal, VerifiedIdentity
from eazy.management.firestore import FirestoreUnitOfWork

pytestmark = [pytest.mark.emulator, pytest.mark.data_emulator]


@pytest.fixture
def wallets(live):  # noqa: F811
    client, repository, actors = live
    client.app.state.settings = Settings(
        _env_file=None,
        EAZY_ENV="test",
        EAZY_FINANCIAL_SIMULATION=True,
        EAZY_TEST_VERIFIER_UIDS=actors["other"][0],
    )
    return live


def post(client, path, headers, body):
    # Import historical multi-scope fixtures through the trusted domain setup.
    # Public V2 creation/retired-endpoint enforcement has separate real-Auth coverage.
    token = headers["Authorization"].removeprefix("Bearer ")
    auth = client.app.state.authentication
    verified = auth.verifier.verify(token)
    uid = verified.uid if isinstance(verified, VerifiedIdentity) else verified
    legacy = seed_legacy_scope(
        client.app.state.management_repository,
        Principal(uid, auth.identities.current_role(uid)),
        path,
        body,
    )
    if legacy is not None:
        return legacy
    response = client.post("/api/v1/" + path, headers=headers, json=body)
    assert response.status_code in {200, 201}, response.text
    return response.json()


def money(wallet, amount, key=None):
    return {
        "destination_wallet_id": wallet["id"],
        "amount": amount,
        "idempotency_key": key or uuid4().hex,
    }


def setup_home(client, owner, tenant):
    prop = post(client, "properties", owner, {"name": "Financial home"})
    point = post(
        client,
        f"properties/{prop['id']}/monitoring-points",
        owner,
        {"name": "Prepaid", "prepaid_enabled": True},
    )
    invitation = post(client, f"properties/{prop['id']}/join-codes", owner, {})
    request = post(client, "join-requests", tenant, {"code": invitation["code"]})
    lease = post(
        client,
        f"join-requests/{request['id']}/approve",
        owner,
        {"monitoring_point_ids": [point["id"]]},
    )
    home = next(
        w
        for w in client.get("/api/v1/wallets/home", headers=owner).json()["items"]
        if w["monitoring_point_id"] == point["id"]
    )
    return home, lease


def test_real_auth_concurrent_transfers_approvals_and_reconciliation(wallets):
    client, repository, actors = wallets
    owner, tenant, admin = [actors[k][1] for k in ("owner", "tenant", "other")]
    home, _ = setup_home(client, owner, tenant)
    personal = client.get("/api/v1/wallets/personal", headers=tenant).json()
    request = post(client, "wallets/topup-requests", tenant, money(personal, "100"))
    assert client.get(f"/api/v1/wallets/{personal['id']}", headers=owner).status_code == 404
    assert client.get(f"/api/v1/wallets/{home['id']}", headers=admin).status_code == 404
    decision = {"idempotency_key": uuid4().hex}
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda _: client.post(
                    f"/api/v1/admin/topup-requests/{request['id']}/approve",
                    headers=admin,
                    json=decision,
                ),
                range(2),
            )
        )
    assert [r.status_code for r in results] == [200, 200]
    assert results[0].json()["transaction_id"] == results[1].json()["transaction_id"]
    requests = [money(home, "80"), money(home, "80")]
    with ThreadPoolExecutor(max_workers=2) as pool:
        transfers = list(
            pool.map(
                lambda body: client.post("/api/v1/wallets/transfers", headers=tenant, json=body),
                requests,
            )
        )
    assert sorted(r.status_code for r in transfers) == [200, 409]
    assert (
        client.get(f"/api/v1/wallets/{personal['id']}", headers=tenant).json()["available_sen"]
        == 2000
    )
    assert (
        client.get(f"/api/v1/wallets/{home['id']}", headers=owner).json()["available_sen"] == 8000
    )
    success_index = next(i for i, response in enumerate(transfers) if response.status_code == 200)
    replay = post(client, "wallets/transfers", tenant, requests[success_index])
    with ThreadPoolExecutor(max_workers=2) as pool:
        replays = list(
            pool.map(
                lambda _: client.post(
                    "/api/v1/wallets/transfers", headers=tenant, json=requests[success_index]
                ),
                range(2),
            )
        )
    assert [r.status_code for r in replays] == [200, 200]
    assert all(r.json()["transaction_id"] == replay["transaction_id"] for r in replays)
    conflict = client.post(
        "/api/v1/wallets/transfers", headers=tenant, json={**requests[success_index], "amount": "1"}
    )
    assert conflict.status_code == 409
    receipt = client.get(f"/api/v1/financial/receipts/{replay['receipt_id']}", headers=owner)
    assert receipt.json()["amount_sen"] == 8000 and receipt.json()["simulated"] is True
    assert personal["id"] not in receipt.text and actors["tenant"][0] not in receipt.text
    for wallet in [personal, home]:
        ledgers = list(
            repository.client.collection("ledgerTransactions")
            .where("wallet_ids", "array_contains", wallet["id"])
            .stream()
        )
        total = 0
        for snap in ledgers:
            ledger = snap.to_dict()
            assert sum(e["delta_sen"] for e in ledger["entries"]) == 0
            total += sum(
                e["delta_sen"]
                for e in ledger["entries"]
                if e["account"] == "wallet:" + wallet["id"]
            )
        assert (
            total
            == client.get(f"/api/v1/wallets/{wallet['id']}", headers=tenant).json()["available_sen"]
        )
    with pytest.raises(AppError, match="IMMUTABLE_RECORD"):
        repository.run(lambda tx: tx.put("ledgerTransactions", replay["transaction_id"], {}))
    with pytest.raises(AppError):
        repository.run(lambda tx: tx.create("ledgerTransactions", replay["transaction_id"], {}))
    # Real end-user Firestore REST requests cannot read or mutate financial records.
    for collection in [
        "wallets",
        "walletOperations",
        "ledgerTransactions",
        "financialAuditEvents",
        "financialDecisions",
        "walletTransactions",
    ]:
        url = (
            f"http://{repository.host}/v1/projects/{client.app.state.settings.project_id}"
            f"/databases/(default)/documents/{collection}/denied"
        )
        assert httpx.get(url, headers=tenant, timeout=10).status_code == 403
        assert httpx.patch(url, headers=tenant, json={"fields": {}}, timeout=10).status_code == 403


def test_real_auth_direct_home_revocation_and_adjustment(wallets):
    client, repository, actors = wallets
    owner, tenant, admin = [actors[k][1] for k in ("owner", "tenant", "other")]
    home, lease = setup_home(client, owner, tenant)
    personal = client.get("/api/v1/wallets/personal", headers=tenant).json()
    topup = post(client, "wallets/topup-requests", tenant, money(home, "10"))
    decision = {"idempotency_key": uuid4().hex}
    assert (
        client.post(
            f"/api/v1/admin/topup-requests/{topup['id']}/approve", headers=owner, json=decision
        ).status_code
        == 403
    )
    post(client, f"admin/topup-requests/{topup['id']}/approve", admin, decision)
    assert (
        client.get(f"/api/v1/wallets/{personal['id']}", headers=tenant).json()["available_sen"] == 0
    )
    pending = post(client, "wallets/topup-requests", tenant, money(home, "20"))
    post(client, f"tenancies/{lease['id']}/end", owner, {"expected_version": 1})
    result = post(
        client,
        f"admin/topup-requests/{pending['id']}/approve",
        admin,
        {"idempotency_key": uuid4().hex},
    )
    assert result["status"] == "failed" and result["failure_code"] == "ACCESS_REVOKED"
    assert client.get(f"/api/v1/wallets/{home['id']}", headers=tenant).status_code == 404
    adjustment = {
        "amount": "1",
        "direction": "debit",
        "reason": "Fixture correction",
        "idempotency_key": uuid4().hex,
    }
    assert (
        client.post(
            f"/api/v1/wallets/{home['id']}/adjustments", headers=admin, json=adjustment
        ).status_code
        == 404
    )
    result = post(client, f"wallets/{home['id']}/adjustments", owner, adjustment)
    assert result["status"] == "posted"
    assert client.get(f"/api/v1/wallets/{home['id']}", headers=owner).json()["available_sen"] == 900
    assert (
        client.get(f"/api/v1/financial/receipts/{result['receipt_id']}", headers=tenant).status_code
        == 404
    )


def test_real_firestore_failed_commit_leaves_no_partial_posting(wallets):
    client, repository, actors = wallets
    owner, tenant, admin = [actors[k][1] for k in ("owner", "tenant", "other")]
    home, _ = setup_home(client, owner, tenant)
    personal = client.get("/api/v1/wallets/personal", headers=tenant).json()
    topup = post(client, "wallets/topup-requests", tenant, money(personal, "100"))
    post(
        client,
        f"admin/topup-requests/{topup['id']}/approve",
        admin,
        {"idempotency_key": uuid4().hex},
    )
    original = FirestoreUnitOfWork.flush

    def fail_flush(unit):
        original(unit)
        raise RuntimeError("Injected failure before commit")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(FirestoreUnitOfWork, "flush", fail_flush)
        assert (
            client.post(
                "/api/v1/wallets/transfers", headers=tenant, json=money(home, "20")
            ).status_code
            == 503
        )
    assert (
        client.get(f"/api/v1/wallets/{personal['id']}", headers=tenant).json()["available_sen"]
        == 10000
    )
    assert client.get(f"/api/v1/wallets/{home['id']}", headers=owner).json()["available_sen"] == 0
    assert (
        client.get(f"/api/v1/wallets/{home['id']}/transactions", headers=owner).json()["items"]
        == []
    )


@pytest.mark.parametrize("revoke", ["tenancy", "prepaid"])
def test_real_firestore_authorization_configuration_race_serializes(wallets, revoke):
    client, repository, actors = wallets
    owner, tenant, admin = [actors[k][1] for k in ("owner", "tenant", "other")]
    home, lease = setup_home(client, owner, tenant)
    pending = post(client, "wallets/topup-requests", tenant, money(home, "10"))

    def approval():
        return client.post(
            f"/api/v1/admin/topup-requests/{pending['id']}/approve",
            headers=admin,
            json={"idempotency_key": uuid4().hex},
        )

    def revocation():
        if revoke == "tenancy":
            return client.post(
                f"/api/v1/tenancies/{lease['id']}/end", headers=owner, json={"expected_version": 1}
            )
        return client.patch(
            f"/api/v1/monitoring-points/{home['monitoring_point_id']}",
            headers=owner,
            json={"name": "Prepaid", "expected_version": 1, "prepaid_enabled": False},
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(approval)
        r = pool.submit(revocation)
        approved, revoked = a.result(), r.result()
    assert approved.status_code == 200
    operation = approved.json()
    balance = (
        repository.client.collection("wallets")
        .document(home["id"])
        .get()
        .to_dict()["available_sen"]
    )
    assert operation["status"] in {"posted", "failed"}
    assert balance == (1000 if operation["status"] == "posted" else 0)
    ledger = repository.client.collection("ledgerTransactions").document(pending["id"]).get()
    assert ledger.exists == (operation["status"] == "posted")
    if revoke == "tenancy":
        assert revoked.status_code == 200
        assert client.get(f"/api/v1/wallets/{home['id']}", headers=tenant).status_code == 404
    else:
        assert revoked.status_code == (409 if balance else 200)
        point = (
            repository.client.collection("monitoringPoints")
            .document(home["monitoring_point_id"])
            .get()
            .to_dict()
        )
        assert point["prepaid_enabled"] == bool(balance)


def test_real_firestore_chronological_history_cursor_and_privacy(wallets):
    from datetime import UTC, datetime, timedelta

    from eazy.wallets.api import service as wallet_dependency
    from eazy.wallets.service import WalletService

    client, repository, actors = wallets
    owner, tenant, admin = [actors[k][1] for k in ("owner", "tenant", "other")]
    home, lease = setup_home(client, owner, tenant)
    service = WalletService(repository, client.app.state.settings)
    client.app.dependency_overrides[wallet_dependency] = lambda: service
    base = datetime.now(UTC) - timedelta(minutes=1)
    for seconds in [0, 3, 1, 3, 2, 3]:
        timestamp = base + timedelta(seconds=seconds)
        service.clock = lambda timestamp=timestamp: timestamp
        request = post(client, "wallets/topup-requests", tenant, money(home, "1"))
        post(
            client,
            f"admin/topup-requests/{request['id']}/approve",
            admin,
            {"idempotency_key": uuid4().hex},
        )
    ledger_before = {
        doc.id: doc.to_dict()
        for doc in repository.client.collection("ledgerTransactions")
        .where("wallet_ids", "array_contains", home["id"])
        .stream()
    }
    expected = sorted(
        [
            doc.to_dict()
            for doc in repository.client.collection("walletTransactions")
            .where("wallet_id", "==", home["id"])
            .stream()
        ],
        key=lambda row: (row["posted_at"], row["id"]),
        reverse=True,
    )
    path = f"/api/v1/wallets/{home['id']}/transactions"

    def page(cursor=None):
        params = {"limit": 2}
        if cursor:
            params["cursor"] = cursor
        response = client.get(path, headers=tenant, params=params)
        assert response.status_code == 200, response.text
        return response.json()

    first = page()
    assert first["items"] == expected[:2]
    assert len({row["posted_at"] for row in first["items"]}) == 1
    newest = base + timedelta(seconds=4)
    service.clock = lambda: newest
    request = post(client, "wallets/topup-requests", tenant, money(home, "1"))
    post(
        client,
        f"admin/topup-requests/{request['id']}/approve",
        admin,
        {"idempotency_key": uuid4().hex},
    )
    rows, cursor = first["items"], first["next_cursor"]
    while cursor:
        following = page(cursor)
        rows += following["items"]
        cursor = following["next_cursor"]
    assert rows == expected and len({row["id"] for row in rows}) == 6
    assert page()["items"][0]["posted_at"] == newest.isoformat()
    assert actors["tenant"][0] not in str(rows)
    assert actors["owner"][0] not in str(rows)
    personal = client.get("/api/v1/wallets/personal", headers=tenant).json()
    request = post(client, "wallets/topup-requests", tenant, money(personal, "1"))
    post(
        client,
        f"admin/topup-requests/{request['id']}/approve",
        admin,
        {"idempotency_key": uuid4().hex},
    )
    private_cursor = client.get(
        f"/api/v1/wallets/{personal['id']}/transactions", headers=tenant
    ).json()["items"][0]["id"]
    for invalid in [private_cursor, "0" * 64]:
        response = client.get(path, headers=owner, params={"cursor": invalid})
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "INVALID_CURSOR"
    assert personal["id"] not in str(rows)
    assert all(
        repository.client.collection("ledgerTransactions").document(key).get().to_dict() == value
        for key, value in ledger_before.items()
    )
    post(client, f"tenancies/{lease['id']}/end", owner, {"expected_version": 1})
    assert (
        client.get(path, headers=tenant, params={"cursor": first["next_cursor"]}).status_code == 404
    )
    assert client.get(path, headers=admin).status_code == 404
