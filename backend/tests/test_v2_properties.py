"""V2 contracts; old fixture-only multi-scope data must never be silently migrated."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient
from management_support import FixtureIdentity, MemoryRepository

from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.main import create_app
from eazy.management.service import ManagementService

OWNER = Principal("owner-a", Role.OWNER)
OTHER = Principal("owner-b", Role.OWNER)
TENANT = Principal("tenant-a", Role.TENANT)


def registration(key="property_request_00001", usage="RENTAL", mode="PREPAID"):
    return {
        "name": "Rental demo",
        "address": "",
        "description": "",
        "usage": usage,
        "billing_mode": mode,
        "idempotency_key": key,
    }


@pytest.fixture
def v2():
    repo = MemoryRepository()
    return repo, ManagementService(repo)


def test_creation_replay_lost_response_and_conflict_are_atomic(v2):
    repo, service = v2
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(lambda _: service.create_property(OWNER, registration()), range(4)))
    assert all(row == rows[0] for row in rows)
    before = deepcopy(repo.records)
    assert ManagementService(repo).create_property(OWNER, registration()) == rows[0]
    assert repo.records == before
    assert sum(c == "properties" for c, _ in repo.records) == 1
    assert sum(c == "monitoringPoints" for c, _ in repo.records) == 1
    assert not any(c == "wallets" for c, _ in repo.records)
    with pytest.raises(AppError, match="IDEMPOTENCY_CONFLICT"):
        service.create_property(OWNER, {**registration(), "name": "Different"})
    assert repo.records == before


@pytest.mark.parametrize(
    "usage,mode,valid",
    [
        ("SELF_USE", "MONITORING_ONLY", True),
        ("SELF_USE", "PREPAID", False),
        ("RENTAL", "MONITORING_ONLY", True),
        ("RENTAL", "PREPAID", True),
    ],
)
def test_modes_and_internal_scope(v2, usage, mode, valid):
    repo, service = v2
    if not valid:
        with pytest.raises(AppError, match="INVALID_MODE"):
            service.create_property(OWNER, registration(usage=usage, mode=mode))
        assert repo.records == {}
        return
    prop = service.create_property(OWNER, registration(usage=usage, mode=mode))
    point = repo.run(lambda tx: service.effective_point(tx, OWNER, prop["id"]))
    assert point["prepaid_enabled"] == (mode == "PREPAID")
    with pytest.raises(AppError, match="PROPERTY_ONLY"):
        service.create_child(OWNER, prop["id"], "monitoring_point", {"name": "Extra"})
    with pytest.raises(AppError):
        repo.run(lambda tx: service.effective_point(tx, OTHER, prop["id"]))


def test_concurrent_cross_property_approvals_one_active_property(v2):
    repo, service = v2
    props = [
        service.create_property(actor, registration("property_request_" + str(i) * 16))
        for i, actor in enumerate([OWNER, OTHER])
    ]
    requests = []
    for actor, prop in zip([OWNER, OTHER], props, strict=True):
        invitation = service.create_invite(actor, prop["id"], 24)
        requests.append(service.submit_join(TENANT, invitation["code"]))

    def approve(pair):
        actor, request = pair
        try:
            return service.decide_join(actor, request["id"], True, [], [])
        except AppError as e:
            return e

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(approve, zip([OWNER, OTHER], requests, strict=True)))
    leases = [x for x in results if isinstance(x, dict)]
    assert len(leases) == 1 and sum(c == "tenancies" for c, _ in repo.records) == 1
    assert sum(isinstance(x, AppError) and x.code == "ACTIVE_TENANCY_EXISTS" for x in results) == 1
    winner = next(i for i, x in enumerate(results) if isinstance(x, dict))
    actor = [OWNER, OTHER][winner]
    assert service.decide_join(actor, requests[winner]["id"], True, [], []) == leases[0]
    service.end_tenancy(actor, leases[0]["id"], 1, "Requested removal")
    with pytest.raises(AppError):
        repo.run(lambda tx: service.effective_point(tx, TENANT, props[winner]["id"]))
    other = 1 - winner
    assert (
        service.decide_join([OWNER, OTHER][other], requests[other]["id"], True, [], [])[
            "property_id"
        ]
        == props[other]["id"]
    )


def test_multiple_tenants_share_one_property_without_scope_picker(v2):
    repo, service = v2
    prop = service.create_property(OWNER, registration())
    code = service.create_invite(OWNER, prop["id"], 24)["code"]
    for tenant in [TENANT, Principal("tenant-b", Role.TENANT)]:
        request = service.submit_join(tenant, code)
        lease = service.decide_join(OWNER, request["id"], True, [], [])
        assert lease["monitoring_point_ids"] == [prop["monitoring_point_id"]]
        assert lease["unit_ids"] == []
    assert sum(c == "monitoringPoints" for c, _ in repo.records) == 1


def test_public_creation_and_retired_endpoints_fail_closed(v2):
    repo, _ = v2
    identity = FixtureIdentity()
    with TestClient(
        create_app(
            Settings(_env_file=None, EAZY_ENV="test"),
            verifier=identity,
            identities=identity,
            management_repository=repo,
        )
    ) as client:
        headers = {"Authorization": "Bearer owner-a"}
        assert client.post("/api/v1/properties", json=registration()).status_code == 401
        r = client.post("/api/v1/properties", json=registration(), headers=headers)
        assert r.status_code == 201, r.text
        prop = r.json()
        for suffix in ["units", "monitoring-points"]:
            before = deepcopy(repo.records)
            denied = client.post(
                f"/api/v1/properties/{prop['id']}/{suffix}", json={"name": "Extra"}, headers=headers
            )
            assert denied.status_code == 409
            assert repo.records == before
        assert (
            client.get(f"/api/v1/properties/{prop['id']}/point", headers=headers).json()["id"]
            == prop["monitoring_point_id"]
        )


def test_legacy_records_are_not_guessed_or_mutated(v2):
    repo, service = v2
    prop = service.create_property(OWNER, {"name": "Legacy"})
    service.create_child(OWNER, prop["id"], "monitoring_point", {"name": "First"})
    service.create_child(OWNER, prop["id"], "monitoring_point", {"name": "Second"})
    before = deepcopy(repo.records)
    with pytest.raises(AppError, match="LEGACY_REVIEW_REQUIRED"):
        repo.run(lambda tx: service.effective_point(tx, OWNER, prop["id"]))
    assert repo.records == before


@pytest.mark.parametrize("bad_balance", [None, "0", False, -1])
def test_removal_unknown_financial_evidence_is_not_zero(v2, bad_balance):
    from eazy.wallets.service import WalletService

    repo, service = v2
    prop = service.create_property(OWNER, registration())
    settings = Settings(_env_file=None, EAZY_ENV="test", EAZY_FINANCIAL_SIMULATION=True)
    wallet = WalletService(repo, settings).homes(OWNER, 20, None)["items"][0]
    repo.records["wallets", wallet["id"]]["available_sen"] = bad_balance
    with pytest.raises(AppError, match="REMOVAL_BLOCKED"):
        service.remove_property(OWNER, prop["id"], 1)
    assert repo.records["properties", prop["id"]]["lifecycle"] == "ACTIVE"


def convert_to_self_use(service, prop):
    return service.edit(
        OWNER,
        "property",
        prop["id"],
        {
            "name": prop["name"],
            "address": "",
            "description": "",
            "usage": "SELF_USE",
            "billing_mode": "MONITORING_ONLY",
        },
        1,
    )


@pytest.mark.parametrize("unknown_balance", [None, "0", False, -1])
def test_mode_conversion_requires_known_financial_evidence(v2, unknown_balance):
    from eazy.wallets.service import WalletService

    repo, service = v2
    prop = service.create_property(OWNER, registration())
    settings = Settings(_env_file=None, EAZY_ENV="test", EAZY_FINANCIAL_SIMULATION=True)
    wallet = WalletService(repo, settings).homes(OWNER, 20, None)["items"][0]
    repo.records["wallets", wallet["id"]]["available_sen"] = unknown_balance
    with pytest.raises(AppError, match="UNKNOWN_FINANCIAL_EVIDENCE"):
        convert_to_self_use(service, prop)
    assert repo.records["properties", prop["id"]]["billing_mode"] == "PREPAID"


def test_mode_conversion_preserves_pending_join_resolution(v2):
    repo, service = v2
    prop = service.create_property(OWNER, registration())
    code = service.create_invite(OWNER, prop["id"], 24)["code"]
    service.submit_join(TENANT, code)
    with pytest.raises(AppError, match="PENDING_JOIN"):
        convert_to_self_use(service, prop)
    assert repo.records["properties", prop["id"]]["usage"] == "RENTAL"


def test_mode_conversion_blocks_orphaned_financial_history(v2):
    from eazy.management.service import digest

    repo, service = v2
    prop = service.create_property(OWNER, registration())
    wallet_id = digest("home:" + prop["monitoring_point_id"])
    repo.records["ledgerTransactions", "orphaned-evidence"] = {
        "id": "orphaned-evidence",
        "wallet_ids": [wallet_id],
    }
    with pytest.raises(AppError, match="UNKNOWN_FINANCIAL_EVIDENCE"):
        convert_to_self_use(service, prop)
