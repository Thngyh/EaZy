"""Ledger-backed simulated control and durable privacy-scoped inbox regression."""

from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from management_support import FixtureIdentity
from test_v2_billing import BillingRig
from test_v2_properties import OWNER, TENANT, registration

from eazy.demonstrations.supply import SupplyPolicy
from eazy.domain import AppError, Principal, Role
from eazy.main import create_app
from eazy.notifications.events import emit, materialize
from eazy.notifications.service import Notifications


@pytest.fixture
def rig():
    r = BillingRig()
    r.settings = r.settings.model_copy(update={"control_demo_enabled": True})
    r.supply = SupplyPolicy(r.repo, r.settings, r.clock)
    return r


def test_owner_stop_survives_funding_and_no_physical_confirmation(rig):
    r = rig
    r.fund("20.00")
    assert r.supply.evaluate(OWNER, r.property["id"])["desired"] == "ON"
    assert (
        r.supply.acknowledge_simulated(OWNER, r.property["id"])["simulated_confirmed_supply"]
        == "ON"
    )
    action = {
        "action": "STOP",
        "token": "stop_request_0000001",
        "reason": "Demo test",
        "confirmed": True,
    }
    r.supply.evaluate(OWNER, r.property["id"], **action)
    r.fund("5.00")
    view = r.supply.evaluate(OWNER, r.property["id"])
    assert view["owner_stop"] and view["desired"] == "OFF"
    assert (
        view["physically_confirmed_supply"] == "UNKNOWN" and view["source"] == "HOME_WALLET_LEDGER"
    )
    r.supply.acknowledge_simulated(OWNER, r.property["id"])
    r.supply.evaluate(
        OWNER,
        r.property["id"],
        action="RESTORE",
        token="restore_request_0001",
        reason="Test complete",
        confirmed=True,
    )
    restored = r.supply.acknowledge_simulated(OWNER, r.property["id"])
    assert not restored["owner_stop"] and restored["simulated_confirmed_supply"] == "ON"
    assert restored["physically_confirmed_supply"] == "UNKNOWN"


def test_push_preview_opt_in_covers_categories_and_revokes_property_access(rig):
    r = rig
    code = r.management.create_invite(OWNER, r.property["id"], 24)["code"]
    request = r.management.submit_join(TENANT, code)
    lease = r.management.decide_join(OWNER, request["id"], True, [], [])
    r.repo.run(
        lambda tx: emit(
            tx,
            "test-push-usage",
            "USAGE",
            "Usage notice",
            r.at.isoformat(),
            property_id=r.property["id"],
        )
    )
    notifications = Notifications(r.repo, clock=r.clock)
    assert notifications.push_preview(TENANT, 50, None)["items"] == []
    assert notifications.push_preference(TENANT, True)["enabled"]
    preview = notifications.push_preview(TENANT, 50, None)
    assert any(item["category"] == "USAGE" for item in preview["items"])
    assert preview["external_delivery"] is False
    assert notifications.push_preview(OWNER, 50, None)["items"] == []
    r.management.end_tenancy(OWNER, lease["id"], 1, "Requested end")
    assert not any(
        item["category"] == "USAGE"
        for item in notifications.push_preview(TENANT, 50, None)["items"]
    )


def test_zero_stops_without_any_auto_transfer_and_small_positive_can_restore(rig):
    r = rig
    assert r.supply.evaluate(OWNER, r.property["id"])["desired"] == "OFF"
    r.fund("0.01")
    restored = r.supply.evaluate(
        OWNER,
        r.property["id"],
        action="RESTORE",
        token="restore_one_sen_0001",
        reason="One sen available",
        confirmed=True,
    )
    assert restored["desired"] == "ON" and restored["available_sen"] == 1
    assert not any(
        c == "wallets" and v["wallet_type"] == "personal" for (c, _), v in r.repo.records.items()
    )


def test_unbound_property_does_not_queue_commands_and_can_archive_legacy_queue(rig):
    r = rig
    prop = r.management.create_property(OWNER, registration("archive_unbound_0001"))
    r.wallets.homes(OWNER, 20, None)
    key = prop["id"]
    state = r.supply.evaluate(OWNER, key)
    assert state["desired"] == "OFF"
    assert state["command"]["status"] == "UNAVAILABLE"
    command = state["command"]
    r.at += timedelta(minutes=2)
    assert r.supply.evaluate(OWNER, key)["command"] == command

    # Older software queued OFF even though no device could acknowledge it.
    stored = r.repo.records["supplyPolicies", key]
    stored["command"] = {**stored["command"], "status": "QUEUED"}
    assert r.management.property_deletion_status(OWNER, key)["can_delete"]
    assert r.management.remove_property(OWNER, key, prop["version"])["lifecycle"] == "REMOVED"
    assert r.repo.records["supplyPolicies", key]["command"]["status"] == "SUPERSEDED"
    assert all(p["id"] != key for p in r.management.list_properties(OWNER, 20, None)["items"])
    assert any(
        p["id"] == key for p in r.management.list_archived_properties(OWNER, 20, None)["items"]
    )


def test_safety_and_permission_and_offline_restore_fail_closed(rig):
    r = rig
    r.fund()
    r.repo.records["safetyLocks", r.property["id"]] = {"locked": True}
    assert r.supply.evaluate(OWNER, r.property["id"])["desired"] == "OFF"
    before = deepcopy(r.repo.records)
    with pytest.raises(AppError, match="RESTORE_BLOCKED"):
        r.supply.evaluate(
            OWNER,
            r.property["id"],
            action="RESTORE",
            token="restore_locked_0001",
            reason="Denied",
            confirmed=True,
        )
    assert r.repo.records.get(("supplyActions", "none")) is None
    assert r.repo.records["supplyPolicies", r.property["id"]]["desired"] == "OFF"
    with pytest.raises(AppError) as denied:
        r.supply.evaluate(
            TENANT,
            r.property["id"],
            action="STOP",
            token="stop_tenant_0000001",
            reason="Denied",
            confirmed=True,
        )
    assert denied.value.status == 403
    assert before["wallets", r.home["id"]] == r.repo.records["wallets", r.home["id"]]


def test_expired_or_balance_changed_command_cannot_be_acknowledged(rig):
    r = rig
    r.fund("0.01")
    r.supply.evaluate(OWNER, r.property["id"])
    r.consume(1)
    view = r.supply.acknowledge_simulated(OWNER, r.property["id"])
    assert view["command"]["status"] == "SUPERSEDED"
    assert view["simulated_confirmed_supply"] == "UNKNOWN"
    r.supply.evaluate(OWNER, r.property["id"])
    r.at += timedelta(seconds=31)
    assert r.supply.acknowledge_simulated(OWNER, r.property["id"])["command"]["status"] == "EXPIRED"


def test_threshold_coalescing_rearming_and_deduplication_without_ai(rig):
    r = rig
    r.fund("20.00")
    r.supply.evaluate(OWNER, r.property["id"])
    r.consume(1600)
    view = r.supply.evaluate(OWNER, r.property["id"])
    assert view["crossed_thresholds_sen"] == [1500, 1000, 500]

    def events():
        return [
            v
            for (c, _), v in r.repo.records.items()
            if c == "notificationEvents" and v["category"] == "LOW_BALANCE"
        ]

    assert len(events()) == 1 and "5.00" in events()[0]["title"]
    r.supply.evaluate(OWNER, r.property["id"])
    assert len(events()) == 1
    r.fund("8.00")
    r.supply.evaluate(OWNER, r.property["id"])
    r.consume(300)
    assert r.supply.evaluate(OWNER, r.property["id"])["crossed_thresholds_sen"] == [1000]
    assert len(events()) == 2


def test_inbox_private_funding_and_current_scope_revocation(rig):
    r = rig
    code = r.management.create_invite(OWNER, r.property["id"], 24)["code"]
    leases = []
    for tenant in [TENANT, Principal("tenant-b", Role.TENANT)]:
        request = r.management.submit_join(tenant, code)
        leases.append(r.management.decide_join(OWNER, request["id"], True, [], []))
    r.fund("20.00")
    materialize(r.repo)
    inbox = Notifications(r.repo, clock=r.clock)
    owner_rows = inbox.global_inbox(OWNER, 50, None)["items"]
    tenant_rows = inbox.global_inbox(TENANT, 50, None)["items"]
    assert any(x["category"] == "TOPUP" for x in owner_rows)
    assert not any(x["category"] == "TOPUP" for x in tenant_rows)
    assert all("recipient_uid" not in x for x in owner_rows + tenant_rows)
    request_event = next(x for x in owner_rows if x["category"] == "JOIN_REQUEST")
    with pytest.raises(AppError):
        inbox.global_read(TENANT, request_event["id"])
    r.supply.evaluate(OWNER, r.property["id"])
    materialize(r.repo)
    r.management.end_tenancy(OWNER, leases[0]["id"], 1, "Access ends now")
    assert all(not row.get("property_id") for row in inbox.global_inbox(TENANT, 50, None)["items"])
    snapshot = deepcopy(r.repo.records)
    materialize(r.repo)
    assert r.repo.records == snapshot


def test_mode_and_removal_dependencies_are_real_and_history_retained(rig):
    r = rig
    with pytest.raises(AppError, match="REMOVAL_BLOCKED"):
        r.management.remove_property(OWNER, r.property["id"], 1)
    point = r.repo.records["monitoringPoints", r.point["id"]]
    r.management.bind_device(OWNER, point["id"], None, point["version"])
    before = {
        k: deepcopy(v)
        for k, v in r.repo.records.items()
        if k[0] in {"deviceBindings", "acceptedReadings", "energyCheckpoints"}
    }
    result = r.management.remove_property(OWNER, r.property["id"], 1)
    assert result["lifecycle"] == "REMOVED"
    assert r.management.list_properties(OWNER, 20, None)["items"] == []
    assert r.management.remove_property(OWNER, r.property["id"], 1) == result
    assert all(r.repo.records[k] == v for k, v in before.items())
    with pytest.raises(AppError):
        r.wallets.topup(
            OWNER,
            {
                "destination_wallet_id": r.home["id"],
                "amount": "5.00",
                "idempotency_key": "removed_funding_0001",
            },
        )


def test_atomic_credit_crossing_is_not_lost_between_policy_polls(rig):
    r = rig
    r.fund("20.00")
    r.consume(1600)
    r.fund("20.00")
    events = [
        v
        for (c, _), v in r.repo.records.items()
        if c == "notificationEvents" and v["category"] == "LOW_BALANCE"
    ]
    assert len(events) == 1 and "5.00" in events[0]["title"]
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 2400
    assert all(r.repo.records["creditAlertStates", r.home["id"]]["armed"].values())


def test_meter_stale_recovery_is_durable_and_not_supply_confirmation(rig):
    from backend.tools.v2_demo_worker import meter_events

    r = rig
    assert meter_events(r.repo, OWNER, r.property["id"], r.clock) == "FRESH"
    r.at += timedelta(seconds=121)
    assert meter_events(r.repo, OWNER, r.property["id"], r.clock) == "STALE"
    assert meter_events(r.repo, OWNER, r.property["id"], r.clock) == "STALE"
    r.reading("102", 1)
    assert meter_events(r.repo, OWNER, r.property["id"], r.clock) == "FRESH"
    rows = [
        v
        for (c, _), v in r.repo.records.items()
        if c == "notificationEvents" and v["category"] in {"METER_OFFLINE", "METER_RECOVERY"}
    ]
    assert sorted(v["category"] for v in rows) == ["METER_OFFLINE", "METER_RECOVERY"]
    assert not any("physically_confirmed_supply" in v for v in rows)


def test_quarantined_epoch_cannot_restore_and_expired_command_can_retry(rig):
    r = rig
    r.fund("5.00")
    first = r.supply.evaluate(OWNER, r.property["id"])
    r.at += timedelta(seconds=31)
    assert r.supply.acknowledge_simulated(OWNER, r.property["id"])["command"]["status"] == "EXPIRED"
    refreshed = r.supply.evaluate(OWNER, r.property["id"])
    assert refreshed["command"]["id"] != first["command"]["id"]
    assert (
        r.supply.acknowledge_simulated(OWNER, r.property["id"])["command"]["status"]
        == "SIMULATED_CONFIRMED"
    )
    epoch = r.point["active_binding_id"]
    r.repo.records["energyEpochs", epoch]["blocked"] = True
    view = r.supply.evaluate(OWNER, r.property["id"])
    assert view["desired"] == "UNKNOWN" and not view["online"]
    with pytest.raises(AppError, match="RESTORE_BLOCKED"):
        r.supply.evaluate(
            OWNER,
            r.property["id"],
            action="RESTORE",
            token="quarantine_restore_01",
            reason="Denied unsafe source",
            confirmed=True,
        )
    assert view["physically_confirmed_supply"] == "UNKNOWN"


def test_worker_tick_reuses_billing_and_scope_then_durable_outbox(rig):
    from backend.tools.v2_demo_worker import tick

    r = rig
    r.reading("102", 120)
    r.fund("5.00")
    verifier = Principal("owner-b", Role.OWNER)

    def role(uid):
        return Role.OWNER if uid in {OWNER.uid, verifier.uid} else None

    first = tick(r.repo, r.settings, role, verifier, r.clock)
    assert any(
        row.get("component") == "billing" and row.get("status") == "ASSESSED" for row in first
    )
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 400
    count = len(r.ledger())
    tick(r.repo, r.settings, role, verifier, r.clock)
    assert len(r.ledger()) == count
    assert r.supply.view(OWNER, r.property["id"])["physically_confirmed_supply"] == "UNKNOWN"


def test_worker_closes_unassessed_previous_month_when_it_resumes(rig):
    from backend.tools.v2_demo_worker import tick

    r = rig
    r.fund("5.00")
    r.reading("102", 120)
    r.at = datetime(2027, 1, 1, tzinfo=UTC)
    verifier = Principal("owner-b", Role.OWNER)
    result = tick(
        r.repo,
        r.settings,
        lambda uid: Role.OWNER if uid in {OWNER.uid, verifier.uid} else None,
        verifier,
        r.clock,
    )
    assert {"component": "month_close", "status": "CLOSED"} in result
    bill = r.billing.bills(OWNER, r.property["id"])["items"][0]
    assert bill["period_key"] == "2026-12" and bill["outstanding_sen"] == 100
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 500


@pytest.mark.parametrize("code,status", [("INVALID_IDENTITY", 401), ("IDENTITY_UNAVAILABLE", 503)])
def test_worker_isolates_unavailable_owner_and_keeps_other_properties_running(rig, code, status):
    from backend.tools.v2_demo_worker import tick

    r = rig
    unavailable = Principal("unavailable-owner", Role.OWNER)
    orphan = r.management.create_property(unavailable, registration("unavailable_owner_property"))
    verifier = Principal("owner-b", Role.OWNER)
    r.reading("102", 120)
    r.fund("5.00")

    def role(uid):
        if uid == unavailable.uid:
            raise AppError(code, "Synthetic identity failure", status)
        return Role.OWNER if uid in {OWNER.uid, verifier.uid} else None

    results = tick(r.repo, r.settings, role, verifier, r.clock)
    assert {"component": "property", "blocked": code} in results
    assert {"component": "billing", "status": "ASSESSED"} in results
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 400
    assert not any(
        row.get("property_id") == orphan["id"]
        for (collection, _), row in r.repo.records.items()
        if collection in {"wallets", "billingPeriods", "supplyPolicies"}
    )


def test_removed_property_owner_can_read_own_financial_history_but_not_post(rig):
    r = rig
    r.fund("5.00")
    actor = Principal(OWNER.uid, Role.OWNER, int(r.at.timestamp()))
    bill = r.consume(100)
    debit = r.repo.records["billingAssessments", bill["last_assessment_id"]]
    r.at = datetime(2027, 1, 1, tzinfo=UTC)
    r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True)
    point = r.repo.records["monitoringPoints", r.point["id"]]
    r.management.bind_device(OWNER, point["id"], None, point["version"])
    review = r.management.property_deletion_status(OWNER, r.property["id"])
    assert review["can_delete"] and review["dependencies"]["available_funds"]
    financial = {
        key: deepcopy(value)
        for key, value in r.repo.records.items()
        if key[0] in {"wallets", "ledgerTransactions", "walletTransactions", "billingPeriods"}
    }
    r.management.remove_property(OWNER, r.property["id"], 1)
    assert all(r.repo.records[key] == value for key, value in financial.items())
    assert r.management.list_properties(OWNER, 20, None)["items"] == []
    assert r.wallets.homes(OWNER, 20, None)["items"] == []
    archived = r.management.list_archived_properties(OWNER, 20, None)["items"]
    assert len(archived) == 1
    assert archived[0]["id"] == r.property["id"]
    assert archived[0]["retained_balance_sen"] == 400
    assert archived[0]["home_wallet_id"] == r.home["id"]
    other_owner = Principal("owner-b", Role.OWNER)
    assert r.management.list_archived_properties(other_owner, 20, None)["items"] == []
    with pytest.raises(AppError):
        r.management.list_archived_properties(TENANT, 20, None)
    assert r.billing.bills(OWNER, r.property["id"])["items"][0]["id"] == bill["id"]
    assert r.billing.bill(OWNER, r.property["id"], bill["id"])["collected_sen"] == 100
    for unauthorized in (TENANT, other_owner):
        with pytest.raises(AppError):
            r.billing.bills(unauthorized, r.property["id"])
        with pytest.raises(AppError):
            r.wallets.detail(unauthorized, r.home["id"])
    with pytest.raises(AppError):
        r.billing.evaluate(OWNER, r.property["id"])
    with pytest.raises(AppError):
        r.wallets.topup(
            OWNER,
            {
                "destination_wallet_id": r.home["id"],
                "amount": "1.00",
                "idempotency_key": "archive_topup_denied_01",
            },
        )
    assert len(r.wallets.history(OWNER, r.home["id"], 20, None)["items"]) == 2
    assert (
        r.wallets.receipt(OWNER, debit["transaction_id"])["transaction_id"]
        == debit["transaction_id"]
    )
    with pytest.raises(AppError):
        r.wallets.history(TENANT, r.home["id"], 20, None)
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 400
    with pytest.raises(AppError):
        r.wallets.adjustment(
            actor,
            r.home["id"],
            {
                "direction": "credit",
                "amount": "1.00",
                "reason": "No posting after removal",
                "idempotency_key": "forbidden_after_delete",
            },
        )


def test_archived_property_endpoint_uses_current_owner_and_finance_configuration(rig):
    r = rig
    r.fund("5.00")
    point = r.repo.records["monitoringPoints", r.point["id"]]
    r.management.bind_device(OWNER, point["id"], None, point["version"])
    r.management.remove_property(OWNER, r.property["id"], 1)
    identity = FixtureIdentity()
    for enabled in (True, False):
        settings = r.settings.model_copy(update={"financial_simulation": enabled})
        with TestClient(
            create_app(
                settings, verifier=identity, identities=identity, management_repository=r.repo
            )
        ) as client:
            path = "/api/v1/properties/archived"
            response = client.get(path, headers={"Authorization": "Bearer owner-a"})
            assert response.status_code == 200
            archived = response.json()["items"][0]
            assert archived["id"] == r.property["id"]
            assert archived["retained_balance_sen"] == (500 if enabled else None)
            assert archived["home_wallet_id"] == (r.home["id"] if enabled else None)
            assert (
                client.get(path, headers={"Authorization": "Bearer owner-b"}).json()["items"] == []
            )
            assert client.get(path, headers={"Authorization": "Bearer tenant-a"}).status_code == 403


def test_unverified_pilot_cannot_be_treated_as_safe_restore_evidence(rig):
    r = rig
    r.fund("5.00")
    bid = r.point["active_binding_id"]
    r.repo.records["deviceBindings", bid].update(
        telemetry_source="PZEM_PILOT", telemetry_origin="UNVERIFIED_DEVICE"
    )
    epoch = deepcopy(r.repo.records["energyEpochs", bid])
    r.repo.records["pilotEnergyEpochs", bid] = epoch
    reading = r.repo.records["acceptedReadings", epoch["last_checkpoint_id"]]
    reading["provenance"] = "PZEM_PILOT"
    assert r.supply.evaluate(OWNER, r.property["id"])["desired"] == "UNKNOWN"
    with pytest.raises(AppError, match="RESTORE_BLOCKED"):
        r.supply.evaluate(
            OWNER,
            r.property["id"],
            action="RESTORE",
            token="pilot_not_accepted_01",
            reason="No measured Demo acceptance",
            confirmed=True,
        )
