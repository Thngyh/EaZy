"""Client confirmation is intent only; independent trusted verification posts credit."""

from copy import deepcopy

import pytest
from fastapi.testclient import TestClient
from management_support import FixtureIdentity
from test_v2_billing import BillingRig
from test_v2_properties import OWNER, TENANT

from eazy.domain import AppError, Principal, Role
from eazy.main import create_app
from eazy.wallets.demo_verifier import drain_demo_payments, verify_demo_payment


@pytest.fixture
def client_rig():
    rig = BillingRig()
    identity = FixtureIdentity()
    with TestClient(
        create_app(
            rig.settings, verifier=identity, identities=identity, management_repository=rig.repo
        )
    ) as client:
        yield rig, client, identity


def intent(rig, actor=OWNER):
    from uuid import uuid4

    return rig.wallets.topup(
        actor,
        {
            "destination_wallet_id": rig.home["id"],
            "amount": "5.00",
            "idempotency_key": "payment_" + uuid4().hex,
        },
    )


def confirm(client, op, uid="owner-a", body=None):
    return client.post(
        f"/api/v1/wallets/topup-requests/{op['id']}/confirm-demo",
        headers={"Authorization": "Bearer " + uid},
        json=body or {},
    )


def test_confirmation_never_mints_or_accepts_verifier_identity(client_rig):
    r, c, identity = client_rig
    op = intent(r)
    before = deepcopy(r.repo.records["wallets", r.home["id"]])
    for _ in range(2):
        result = confirm(c, op)
        assert result.status_code == 200 and result.json()["status"] == "pending"
    assert r.repo.records["wallets", r.home["id"]] == before
    assert not r.ledger()
    assert confirm(c, op, body={"verification_actor_uid": "owner-b"}).status_code == 422
    assert confirm(c, op, "tenant-a").status_code == 404
    denied = c.post(
        f"/api/v1/admin/topup-requests/{op['id']}/approve",
        headers={"Authorization": "Bearer owner-a"},
        json={"idempotency_key": "untrusted_approval_01"},
    )
    assert denied.status_code == 403
    with pytest.raises(AppError):
        drain_demo_payments(r.wallets, OWNER, identity.current_role)
    assert not r.ledger()
    verifier = Principal("owner-b", Role.OWNER)
    assert drain_demo_payments(r.wallets, verifier, identity.current_role) == 1
    assert drain_demo_payments(r.wallets, verifier, identity.current_role) == 0
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 500
    assert len(r.ledger()) == 1
    assert r.ledger()[0]["posting_actor_uid"] == verifier.uid


def test_unconfirmed_requests_cannot_starve_confirmed_worker_queue(client_rig):
    r, c, identity = client_rig
    for _ in range(12):
        intent(r)
    confirmed = intent(r)
    assert confirm(c, confirmed).status_code == 200
    assert (
        drain_demo_payments(
            r.wallets, Principal("owner-b", Role.OWNER), identity.current_role, budget=1
        )
        == 1
    )
    assert len(r.ledger()) == 1
    assert (
        sum(
            v["status"] == "pending"
            for (col, _), v in r.repo.records.items()
            if col == "walletOperations"
        )
        == 12
    )


def test_rejected_and_revoked_request_cannot_credit_or_be_replayed(client_rig):
    r, c, identity = client_rig
    rejected = intent(r)
    confirm(c, rejected)
    verifier = Principal("owner-b", Role.OWNER)
    result = verify_demo_payment(
        r.wallets, rejected["id"], verifier, identity.current_role, approve=False
    )
    assert result["status"] == "rejected" and not r.ledger()
    with pytest.raises(AppError, match="IDEMPOTENCY_CONFLICT"):
        verify_demo_payment(r.wallets, rejected["id"], verifier, identity.current_role)
    code = r.management.create_invite(OWNER, r.property["id"], 24)["code"]
    request = r.management.submit_join(TENANT, code)
    lease = r.management.decide_join(OWNER, request["id"], True, [], [])
    pending = intent(r, TENANT)
    assert confirm(c, pending, "tenant-a").status_code == 200
    r.management.end_tenancy(OWNER, lease["id"], 1, "Test revocation")
    result = verify_demo_payment(r.wallets, pending["id"], verifier, identity.current_role)
    assert result["status"] == "failed" and result["failure_code"] == "ACCESS_REVOKED"
    assert not r.ledger()


def test_no_client_can_start_second_fictional_supply_balance(client_rig):
    r, c, _ = client_rig
    c.app.state.settings = r.settings.model_copy(update={"control_demo_enabled": True})
    # create_app constructs the legacy service only when the flag is enabled.
    from eazy.demonstrations.service import ControlDemonstrations

    c.app.state.control_demonstrations = ControlDemonstrations(r.repo)
    response = c.get(
        f"/api/v1/monitoring-points/{r.point['id']}/demonstrations/control",
        headers={"Authorization": "Bearer owner-a"},
    )
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "LEGACY_DEMO_RETIRED"
    assert not r.ledger()


def test_legacy_owner_personal_wallet_cannot_receive_new_credit(client_rig):
    r, c, identity = client_rig
    # Trusted historical fixture import only; the public personal route denies Owner.
    legacy = r.repo.run(lambda tx: r.wallets.ensure(tx, OWNER, r.at.isoformat()))
    with pytest.raises(AppError, match="TENANT_REQUIRED"):
        r.wallets.topup(
            OWNER,
            {
                "destination_wallet_id": legacy["id"],
                "amount": "1.00",
                "idempotency_key": "legacy_owner_no_new_credit",
            },
        )
    assert r.wallets.history(OWNER, legacy["id"], 20, None)["items"] == []
    assert not r.ledger()
    assert (
        c.get("/api/v1/wallets/personal", headers={"Authorization": "Bearer owner-a"}).status_code
        == 403
    )

    def import_pending(tx):
        op, _ = r.wallets.operation(
            tx,
            OWNER,
            "topup",
            {
                "destination_wallet_id": legacy["id"],
                "amount": "1.00",
                "idempotency_key": "legacy_pending_before_v2",
            },
            r.at.isoformat(),
        )
        tx.create("walletOperations", op["id"], op)
        return op

    pending = r.repo.run(import_pending)
    result = verify_demo_payment(
        r.wallets, pending["id"], Principal("owner-b", Role.OWNER), identity.current_role
    )
    assert result["status"] == "failed" and result["failure_code"] == "ACCESS_REVOKED"
    assert not r.ledger() and r.wallets.detail(OWNER, legacy["id"])["available_sen"] == 0
