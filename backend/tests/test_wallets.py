"""Financial invariants using an explicit serializable in-memory test adapter."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import UTC, datetime

import pytest
from backend.tests.management_support import FixtureIdentity, MemoryRepository
from fastapi.testclient import TestClient

from eazy.config import Settings
from eazy.domain import AppError, Principal, Role, VerifiedIdentity
from eazy.main import create_app
from eazy.management.service import ManagementService, digest
from eazy.wallets.models import parse_sen
from eazy.wallets.service import WalletService


@pytest.fixture
def finance():
    repository = MemoryRepository()
    settings = Settings(
        _env_file=None,
        EAZY_ENV="test",
        EAZY_FINANCIAL_SIMULATION=True,
        EAZY_TEST_VERIFIER_UIDS="owner-b",
    )
    now = datetime.now(UTC)
    owner = Principal("owner-a", Role.OWNER, int(now.timestamp()))
    tenant = Principal("tenant-a", Role.TENANT, int(now.timestamp()))
    admin = Principal("owner-b", Role.OWNER)
    management = ManagementService(repository)
    prop = management.create_property(owner, {"name": "Finance", "address": "", "description": ""})
    point = management.create_child(
        owner,
        prop["id"],
        "monitoring_point",
        {"name": "Prepaid", "description": "", "unit_id": None, "prepaid_enabled": True},
    )
    invite = management.create_invite(owner, prop["id"], 24)
    request = management.submit_join(tenant, invite["code"])
    lease = management.decide_join(owner, request["id"], True, [], [point["id"]])
    service = WalletService(repository, settings, lambda: now)
    home = service.homes(owner, 20, None)["items"][0]
    return service, repository, management, owner, tenant, admin, home, lease


def body(wallet, amount="100.00", key="request_00000001"):
    return {
        "destination_wallet_id": wallet["id"],
        "amount": amount,
        "currency": "MYR",
        "idempotency_key": key,
    }


def fund(service, actor, admin, wallet, amount="100.00", key="request_00000001"):
    op = service.topup(actor, body(wallet, amount, key))
    return service.decide(admin, op["id"], True, {"idempotency_key": key}, lambda uid: actor.role)


@pytest.mark.parametrize(
    "amount, expected", [("0.01", 1), ("1", 100), ("1.2", 120), ("1000.00", 100000)]
)
def test_decimal_precision(amount, expected):
    assert parse_sen(amount, 100000) == expected


@pytest.mark.parametrize(
    "amount",
    [
        "0",
        "-1",
        "NaN",
        "Infinity",
        "1e2",
        "1.001",
        " 1",
        "1.",
        ".1",
        "1000.01",
        True,
        1.2,
        None,
        "١٢",
    ],
)
def test_invalid_money(amount):
    with pytest.raises(AppError, match="INVALID_AMOUNT"):
        parse_sen(amount, 100000)


def test_unique_wallets_scope_and_nonprepaid(finance):
    s, repo, m, owner, tenant, admin, home, lease = finance
    with ThreadPoolExecutor(max_workers=2) as pool:
        personal = list(pool.map(lambda _: s.personal(tenant), range(2)))
    assert personal[0] == personal[1]
    assert s.homes(tenant, 20, None)["items"][0]["id"] == home["id"]
    for actor, key in [(owner, personal[0]["id"]), (admin, home["id"])]:
        with pytest.raises(AppError) as error:
            s.detail(actor, key)
        assert error.value.status == 404
    point = m.create_child(
        owner,
        home["property_id"],
        "monitoring_point",
        {"name": "Not prepaid", "description": "", "unit_id": None, "prepaid_enabled": False},
    )
    assert digest("home:" + point["id"]) not in [w["id"] for w in s.homes(owner, 20, None)["items"]]


def test_pending_rejected_approval_and_receipts(finance):
    s, repo, _, owner, tenant, admin, home, _ = finance
    personal = s.personal(tenant)
    op = s.topup(tenant, body(personal))
    assert s.detail(tenant, personal["id"])["available_sen"] == 0
    with pytest.raises(AppError):
        s.decide(
            owner, op["id"], True, {"idempotency_key": "verify_000000001"}, lambda uid: tenant.role
        )
    rejected = s.decide(
        admin, op["id"], False, {"idempotency_key": "verify_000000001"}, lambda uid: tenant.role
    )
    assert rejected["status"] == "rejected"
    assert s.detail(tenant, personal["id"])["available_sen"] == 0
    assert not [v for (c, _), v in repo.records.items() if c == "ledgerTransactions"]
    approved = fund(s, tenant, admin, personal, key="request_00000002")
    assert s.receipt(tenant, approved["receipt_id"])["amount_sen"] == 10000
    with pytest.raises(AppError):
        s.receipt(owner, approved["receipt_id"])
    assert s.detail(tenant, personal["id"])["available_sen"] == 10000


def test_concurrent_transfers_conserve_and_do_not_overspend(finance):
    s, repo, _, _, tenant, admin, home, _ = finance
    personal = s.personal(tenant)
    fund(s, tenant, admin, personal)

    def transfer(key):
        try:
            return s.transfer(tenant, body(home, "80", key))["status"]
        except AppError as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(transfer, ["transfer_00000001", "transfer_00000002"]))
    assert sorted(outcomes) == ["INSUFFICIENT_FUNDS", "posted"]
    assert s.detail(tenant, personal["id"])["available_sen"] == 2000
    assert s.detail(tenant, home["id"])["available_sen"] == 8000
    ledgers = [v for (c, _), v in repo.records.items() if c == "ledgerTransactions"]
    assert len(ledgers) == 2
    for ledger in ledgers:
        assert sum(e["delta_sen"] for e in ledger["entries"]) == 0
    for wallet in [home, personal]:
        total = sum(
            e["delta_sen"]
            for ledger in ledgers
            for e in ledger["entries"]
            if e["account"] == "wallet:" + wallet["id"]
        )
        assert s.detail(tenant, wallet["id"])["available_sen"] == total


def test_duplicate_post_and_conflicting_payload(finance):
    s, repo, _, _, tenant, admin, home, _ = finance
    personal = s.personal(tenant)
    op = s.topup(tenant, body(personal))

    def approve(_):
        return s.decide(
            admin, op["id"], True, {"idempotency_key": "verify_000000001"}, lambda uid: tenant.role
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        approvals = list(pool.map(approve, range(2)))
    assert approvals[0] == approvals[1]
    with pytest.raises(AppError, match="IDEMPOTENCY_CONFLICT"):
        s.topup(tenant, body(personal, "50"))
    request = body(home, "20", "transfer_00000001")
    first = s.transfer(tenant, request)
    assert s.transfer(tenant, request) == first
    with pytest.raises(AppError, match="IDEMPOTENCY_CONFLICT"):
        s.transfer(tenant, {**request, "amount": "30"})
    with pytest.raises(AppError, match="IDEMPOTENCY_CONFLICT"):
        s.decide(
            admin, op["id"], False, {"idempotency_key": "verify_000000001"}, lambda uid: tenant.role
        )
    assert s.detail(tenant, personal["id"])["available_sen"] == 8000


def test_direct_home_revocation_and_balance_preservation(finance):
    s, repo, m, owner, tenant, admin, home, lease = finance
    personal = s.personal(tenant)
    funded = fund(s, tenant, admin, home, "20")
    pending = s.topup(tenant, body(home, "30", "request_00000002"))
    assert s.detail(tenant, personal["id"])["available_sen"] == 0
    m.end_tenancy(owner, lease["id"], lease["version"], "Ended")
    decision = s.decide(
        admin, pending["id"], True, {"idempotency_key": "verify_000000001"}, lambda uid: tenant.role
    )
    assert decision["status"] == "failed"
    assert s.detail(owner, home["id"])["available_sen"] == 2000
    for action in [
        lambda: s.detail(tenant, home["id"]),
        lambda: s.history(tenant, home["id"], 20, None),
        lambda: s.receipt(tenant, funded["receipt_id"]),
        lambda: s.transfer(tenant, body(home, "1", "transfer_00000001")),
    ]:
        with pytest.raises(AppError):
            action()


def test_adjustment_scope_recent_auth_reason_and_funded_prepaid_guard(finance):
    s, repo, m, owner, tenant, admin, home, _ = finance
    request = {
        "amount": "5",
        "currency": "MYR",
        "idempotency_key": "adjustment_00001",
        "direction": "credit",
        "reason": "Correct simulation fixture",
    }
    for actor in [
        tenant,
        admin,
        Principal(owner.uid, owner.role),
        Principal(owner.uid, owner.role, owner.auth_time - 301),
        Principal(owner.uid, owner.role, owner.auth_time + 1),
    ]:
        with pytest.raises(AppError):
            s.adjustment(actor, home["id"], request)
    op = s.adjustment(owner, home["id"], request)
    assert s.adjustment(owner, home["id"], request) == op
    assert s.detail(owner, home["id"])["available_sen"] == 500
    with pytest.raises(AppError, match="INSUFFICIENT_FUNDS"):
        s.adjustment(
            owner,
            home["id"],
            {**request, "direction": "debit", "amount": "6", "idempotency_key": "adjustment_00002"},
        )
    point = m.read(owner, "monitoring_point", home["monitoring_point_id"])
    with pytest.raises(AppError, match="FUNDED_WALLET"):
        m.edit(owner, "monitoring_point", point["id"], {"prepaid_enabled": False}, point["version"])
    s.adjustment(
        owner, home["id"], {**request, "direction": "debit", "idempotency_key": "adjustment_00003"}
    )
    m.edit(owner, "monitoring_point", point["id"], {"prepaid_enabled": False}, point["version"])
    assert repo.records["wallets", home["id"]]["available_sen"] == 0


def test_history_pagination_privacy_and_immutability(finance):
    s, repo, _, owner, tenant, admin, home, _ = finance
    personal = s.personal(tenant)
    fund(s, tenant, admin, personal)
    for i in range(3):
        s.transfer(tenant, body(home, "1", f"transfer_0000000{i}"))
    first = s.history(owner, home["id"], 2, None)
    second = s.history(owner, home["id"], 2, first["next_cursor"])
    assert len(first["items"]) == 2 and len(second["items"]) == 1
    assert second["next_cursor"] is None
    displayed = str(first) + str(second)
    assert tenant.uid not in displayed and personal["id"] not in displayed
    ledger = next(v for (c, _), v in repo.records.items() if c == "ledgerTransactions")
    for method in ["create", "put"]:
        with pytest.raises(AppError):
            repo.run(
                lambda tx, method=method: getattr(tx, method)(
                    "ledgerTransactions", ledger["id"], {}
                )
            )


def test_simulation_explicitly_required_and_self_approval_denied(finance):
    s, repo, _, owner, tenant, admin, home, _ = finance
    verifier_as_tenant = Principal(admin.uid, Role.TENANT)
    op = s.topup(verifier_as_tenant, body(s.personal(verifier_as_tenant)))
    with pytest.raises(AppError, match="SELF_APPROVAL_FORBIDDEN"):
        s.decide(
            admin, op["id"], True, {"idempotency_key": "verify_000000001"}, lambda uid: admin.role
        )
    s.settings.financial_simulation = False
    with pytest.raises(AppError, match="SIMULATION_DISABLED"):
        s.personal(tenant)
    s.settings.financial_simulation = True
    s.settings.use_emulators = False
    with pytest.raises(AppError, match="SIMULATION_DISABLED"):
        s.transfer(tenant, body(home))


def test_write_failure_rolls_back_balances_and_ledger(finance):
    s, repo, _, _, tenant, admin, home, _ = finance
    personal = s.personal(tenant)
    fund(s, tenant, admin, personal)
    original = deepcopy(repo.records)
    run = repo.run

    def interrupted(callback):
        def execute(tx):
            callback(tx)
            raise RuntimeError("Injected commit failure")

        return run(execute)

    repo.run = interrupted
    with pytest.raises(RuntimeError):
        s.transfer(tenant, body(home, "20", "transfer_00000001"))
    assert repo.records == original


def test_api_contracts_and_auth_claim_propagation(finance):
    s, repo, _, owner, _, _, home, _ = finance

    class Identity(FixtureIdentity):
        def verify(self, token):
            return VerifiedIdentity(super().verify(token), owner.auth_time)

    identity = Identity()
    with TestClient(
        create_app(s.settings, verifier=identity, identities=identity, management_repository=repo)
    ) as client:
        assert client.get("/api/v1/wallets/personal").status_code == 401
        headers = {"Authorization": "Bearer owner-a"}
        assert client.get("/api/v1/wallets/personal", headers=headers).status_code == 403
        tenant_headers = {"Authorization": "Bearer tenant-a"}
        wallet = client.get("/api/v1/wallets/personal", headers=tenant_headers).json()
        assert wallet["wallet_type"] == "personal"
        for data in [
            {"amount": 1.2},
            {"amount": "1", "currency": "USD"},
            {"amount": "1", "user_uid": "owner-b"},
        ]:
            result = client.post(
                "/api/v1/wallets/topup-requests",
                headers=tenant_headers,
                json={**body(wallet), **data},
            )
            assert result.status_code == 422
        result = client.post(
            f"/api/v1/wallets/{home['id']}/adjustments",
            headers=headers,
            json={
                "amount": "1",
                "direction": "credit",
                "reason": " ",
                "idempotency_key": "adjustment_00001",
            },
        )
        assert result.status_code == 422
        result = client.post(
            f"/api/v1/wallets/{home['id']}/adjustments",
            headers=headers,
            json={
                "amount": "1",
                "direction": "credit",
                "reason": "Correction",
                "idempotency_key": "adjustment_00001",
            },
        )
        assert result.status_code == 200


def test_declined_key_stays_declined_after_funding_and_home_uniqueness(finance):
    s, repo, m, owner, tenant, admin, home, _ = finance
    request = body(home, "1", "declined_00000001")
    with pytest.raises(AppError, match="INSUFFICIENT_FUNDS"):
        s.transfer(tenant, request)
    personal = s.personal(tenant)
    fund(s, tenant, admin, personal)
    with pytest.raises(AppError, match="INSUFFICIENT_FUNDS"):
        s.transfer(tenant, request)
    assert s.detail(tenant, personal["id"])["available_sen"] == 10000
    assert s.detail(tenant, home["id"])["available_sen"] == 0
    point = m.create_child(
        owner,
        home["property_id"],
        "monitoring_point",
        {"name": "Independent", "description": "", "unit_id": None, "prepaid_enabled": True},
    )
    homes = s.homes(owner, 20, None)["items"]
    second = next(w for w in homes if w["monitoring_point_id"] == point["id"])
    assert second["id"] != home["id"] and second["available_sen"] == 0
    assert s.homes(tenant, 20, None)["items"] == [s.detail(tenant, home["id"])]


def test_concurrent_same_key_posts_one_transfer(finance):
    s, repo, _, _, tenant, admin, home, _ = finance
    personal = s.personal(tenant)
    fund(s, tenant, admin, personal)
    request = body(home, "80", "concurrent_00001")
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: s.transfer(tenant, request), range(2)))
    assert outcomes[0] == outcomes[1]
    assert s.detail(tenant, personal["id"])["available_sen"] == 2000
    assert s.detail(tenant, home["id"])["available_sen"] == 8000
    assert len([v for (c, _), v in repo.records.items() if c == "ledgerTransactions"]) == 2


def test_frozen_wallet_role_revocation_and_currency_fail_closed(finance):
    s, repo, _, _, tenant, admin, home, _ = finance
    personal = s.personal(tenant)
    with pytest.raises(AppError, match="INVALID_CURRENCY"):
        s.topup(tenant, {**body(personal), "currency": "USD"})
    op = s.topup(tenant, body(home))
    result = s.decide(
        admin, op["id"], True, {"idempotency_key": "verification_0001"}, lambda uid: None
    )
    assert result["status"] == "failed"
    repo.run(lambda tx: tx.put("wallets", personal["id"], {**personal, "status": "frozen"}))
    with pytest.raises(AppError, match="INACTIVE_WALLET"):
        s.topup(tenant, body(personal))
    assert s.detail(tenant, home["id"])["available_sen"] == 0


def test_history_newest_first_ties_and_pagination_during_new_post(finance):
    from datetime import timedelta

    s, repo, _, owner, tenant, admin, home, _ = finance
    base = datetime.now(UTC)
    for i, seconds in enumerate([0, 3, 1, 3, 2, 3]):
        timestamp = base + timedelta(seconds=seconds)
        s.clock = lambda timestamp=timestamp: timestamp
        fund(s, tenant, admin, home, "1", f"history_request_{i:04d}")
    original = {
        key: deepcopy(record)
        for key, record in repo.records.items()
        if key[0] in {"ledgerTransactions", "walletTransactions"}
    }
    expected = sorted(
        [
            record
            for (collection, _), record in original.items()
            if collection == "walletTransactions" and record["wallet_id"] == home["id"]
        ],
        key=lambda row: (row["posted_at"], row["id"]),
        reverse=True,
    )
    first = s.history(owner, home["id"], 2, None)
    assert first["items"] == expected[:2]
    assert len({row["posted_at"] for row in first["items"]}) == 1
    newest = base + timedelta(seconds=4)
    s.clock = lambda: newest
    fund(s, tenant, admin, home, "1", "new_history_request")
    cursor = first["next_cursor"]
    rows = first["items"]
    while cursor:
        page = s.history(owner, home["id"], 2, cursor)
        rows += page["items"]
        cursor = page["next_cursor"]
    assert rows == expected
    assert len({row["id"] for row in rows}) == 6
    assert s.history(owner, home["id"], 1, None)["items"][0]["posted_at"] == newest.isoformat()
    assert all(repo.records[key] == record for key, record in original.items())
    assert tenant.uid not in str(rows)


def test_history_cursor_is_wallet_scoped_and_rechecks_revocation(finance):
    s, _, m, owner, tenant, admin, home, lease = finance
    personal = s.personal(tenant)
    fund(s, tenant, admin, personal)
    foreign_cursor = s.history(tenant, personal["id"], 1, None)["items"][0]["id"]
    for cursor in [foreign_cursor, "0" * 64]:
        with pytest.raises(AppError) as error:
            s.history(owner, home["id"], 1, cursor)
        assert error.value.code == "INVALID_CURSOR" and error.value.status == 422
    with pytest.raises(AppError) as error:
        s.history(owner, personal["id"], 1, foreign_cursor)
    assert error.value.status == 404
    fund(s, tenant, admin, home, "1", "home_history_request")
    cursor = s.history(tenant, home["id"], 1, None)["items"][0]["id"]
    m.end_tenancy(owner, lease["id"], lease["version"], "End history access")
    with pytest.raises(AppError) as error:
        s.history(tenant, home["id"], 1, cursor)
    assert error.value.status == 404
