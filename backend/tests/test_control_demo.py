"""Synthetic-only policy/control invariants; no financial or physical adapter."""

from typing import cast

import pytest

from eazy.demonstrations.control import ControlDemo
from eazy.domain import AppError, Principal, Role

OWNER = Principal("demo-owner", Role.OWNER)
TENANT = Principal("demo-tenant", Role.TENANT)


class Scope:
    def __init__(self):
        self.active = {OWNER.uid, TENANT.uid}
        self.calls = []

    def __call__(self, actor):
        self.calls.append(actor.uid)
        if actor.uid not in self.active:
            raise AppError("RESOURCE_NOT_FOUND", "No current demo access.", 404)


def scenario(*, credit=10000, prepaid=True):
    scope = Scope()
    demo = ControlDemo(
        session="synthetic-fixture-only",
        binding="synthetic-binding",
        owner_uid=OWNER.uid,
        authorize=scope,
        prepaid_enabled=prepaid,
        fixture_credit_sen=credit,
        command_ttl_seconds=30,
        max_attempts=3,
    )
    return demo, scope


def inputs(demo, *, credit=10000, evaluated=False, safety=False, online=True):
    demo.fixture_inputs(
        credit_sen=credit, transfer_evaluated=evaluated, safety_locked=safety, online=online
    )


def test_owner_stop_survives_simulated_top_up_and_restore_never_bypasses_zero_or_safety():
    demo, _ = scenario(credit=0)
    demo.owner_stop(OWNER, key="stop", confirmed=True)
    assert demo.owner_restore(OWNER, key="blocked-zero") == "SIMULATED_RESTORE_BLOCKED"
    assert demo.view(OWNER)["owner_stop"] is True
    demo.tenant_top_up(TENANT, key="top-up", amount_sen=1000)
    assert demo.view(TENANT)["desired"] == "OFF"
    assert demo.view(TENANT)["owner_stop"] is True
    inputs(demo, credit=1000, safety=True)
    assert demo.owner_restore(OWNER, key="blocked-safety") == "SIMULATED_RESTORE_BLOCKED"
    assert demo.view(OWNER)["safety_lock"] is True
    inputs(demo, credit=1000, safety=False)
    assert demo.owner_restore(OWNER, key="restore") == "SIMULATED_RESTORE_REQUESTED"
    assert demo.view(TENANT)["desired"] == "ON"
    assert demo.view(TENANT)["physically_confirmed_supply"] == "UNKNOWN"


def test_transfer_evaluation_cannot_be_invented_to_trigger_cutoff():
    demo, _ = scenario(credit=0)
    assert demo.view(OWNER)["desired"] == "UNKNOWN"
    assert demo.dispatch(OWNER, key="unresolved", now=1) is None
    inputs(demo, credit=0, evaluated=True)
    assert demo.dispatch(OWNER, key="unresolved", now=2) is None
    command = demo.dispatch(OWNER, key="fresh-evaluated", now=3)
    assert command is not None and command.desired == "OFF"
    assert demo.view(OWNER)["physically_confirmed_supply"] == "UNKNOWN"


def test_monitoring_only_zero_credit_has_no_cutoff_or_demo_funding():
    demo, _ = scenario(credit=0, prepaid=False)
    inputs(demo, credit=0, evaluated=True)
    assert demo.view(TENANT)["desired"] == "ON"
    with pytest.raises(AppError, match="Monitoring-only"):
        demo.tenant_top_up(TENANT, key="invalid-top-up", amount_sen=100)
    assert demo.view(TENANT)["fixture_available_sen"] == 0


def test_offline_never_means_off_and_transport_receipt_is_not_confirmation():
    demo, _ = scenario()
    command = demo.dispatch(OWNER, key="online-later", now=0)
    assert command is not None
    assert demo.send_attempt(command.id, now=1).attempts == 0
    assert demo.view(TENANT)["simulated_confirmed_supply"] == "UNKNOWN"
    inputs(demo, online=True)
    sent = demo.send_attempt(command.id, now=2)
    assert sent.status == "SENT" and sent.attempts == 1
    assert demo.view(OWNER)["simulated_confirmed_supply"] == "UNKNOWN"
    assert demo.simulated_ack(command.id, binding="synthetic-binding", observed="ON", now=3)
    inputs(demo, online=False)
    view = demo.view(TENANT)
    assert view["simulated_confirmed_supply"] == "ON" and view["online"] is False
    assert view["physically_confirmed_supply"] == "UNKNOWN"


def test_expired_commands_cannot_execute_or_revive_via_duplicate_key():
    demo, _ = scenario()
    inputs(demo)
    old = demo.dispatch(OWNER, key="old", now=0)
    assert old is not None
    assert demo.send_attempt(old.id, now=30).status == "EXPIRED"
    duplicate = demo.dispatch(OWNER, key="old", now=31)
    assert duplicate is not None and duplicate.id == old.id
    assert demo.send_attempt(duplicate.id, now=31).status == "EXPIRED"
    fresh = demo.dispatch(OWNER, key="fresh", now=32)
    assert fresh is not None and fresh.id != old.id
    assert demo.send_attempt(fresh.id, now=32).status == "SENT"


def test_reconnect_dispatches_only_latest_policy_and_delayed_ack_is_honest():
    demo, _ = scenario()
    inputs(demo)
    old = demo.dispatch(OWNER, key="old-on", now=1)
    assert old is not None
    demo.send_attempt(old.id, now=1)
    demo.owner_stop(OWNER, key="stop", confirmed=True)
    latest = demo.dispatch(OWNER, key="latest-off", now=2)
    assert latest is not None and latest.desired == "OFF"
    assert demo.send_attempt(old.id, now=2).status == "SUPERSEDED"
    assert not demo.simulated_ack(old.id, binding="synthetic-binding", observed="ON", now=3)
    state = demo.view(OWNER)
    assert state["desired"] == "OFF" and state["simulated_confirmed_supply"] == "ON"
    assert demo.send_attempt(latest.id, now=4).status == "SENT"
    assert demo.simulated_ack(latest.id, binding="synthetic-binding", observed="OFF", now=5)
    before = demo.view(OWNER)
    assert not demo.simulated_ack(old.id, binding="synthetic-binding", observed="ON", now=6)
    assert demo.view(OWNER) == before  # Duplicate stale observation cannot erase newer evidence.


def test_command_retry_budget_and_failed_ack_do_not_claim_supply():
    demo, _ = scenario()
    inputs(demo)
    command = demo.dispatch(OWNER, key="retry", now=0)
    assert command is not None
    for now in range(1, 4):
        assert demo.send_attempt(command.id, now=now).attempts == now
    assert demo.send_attempt(command.id, now=4).status == "FAILED"
    assert not demo.simulated_ack(command.id, binding="synthetic-binding", observed="ON", now=5)
    assert demo.view(OWNER)["physically_confirmed_supply"] == "UNKNOWN"


def test_wrong_binding_does_not_change_simulated_observation():
    demo, _ = scenario()
    command = demo.dispatch(OWNER, key="cmd", now=0)
    assert command is not None
    before = demo.view(TENANT)
    with pytest.raises(AppError, match="different binding"):
        demo.simulated_ack(command.id, binding="new-binding", observed="OFF", now=1)
    assert demo.view(TENANT) == before


@pytest.mark.parametrize("operation", ["view", "stop", "restore", "topup", "dispatch"])
def test_current_scope_revocation_is_checked_before_every_user_operation(operation):
    demo, scope = scenario()
    before = demo.view(OWNER)
    actor = TENANT if operation == "topup" else OWNER
    scope.active.remove(actor.uid)
    with pytest.raises(AppError) as failed:
        match operation:
            case "view":
                demo.view(actor)
            case "stop":
                demo.owner_stop(actor, key="stop", confirmed=True)
            case "restore":
                demo.owner_restore(actor, key="restore")
            case "topup":
                demo.tenant_top_up(actor, key="topup", amount_sen=1000)
            case "dispatch":
                demo.dispatch(actor, key="cmd", now=0)
    assert failed.value.status == 404
    scope.active.add(actor.uid)
    assert demo.view(OWNER) == before


@pytest.mark.parametrize("operation", ["stop", "restore", "dispatch"])
def test_tenant_cannot_issue_owner_actions(operation):
    demo, _ = scenario()
    with pytest.raises(AppError) as failed:
        match operation:
            case "stop":
                demo.owner_stop(TENANT, key="stop", confirmed=True)
            case "restore":
                demo.owner_restore(TENANT, key="restore")
            case "dispatch":
                demo.dispatch(TENANT, key="dispatch", now=0)
    assert failed.value.status == 403
    assert demo.view(TENANT)["owner_stop"] is False


def test_ai_and_device_roles_cannot_initiate_demo_commands():
    demo, _ = scenario()
    for role in ["AI", "DEVICE"]:
        with pytest.raises(AppError) as failed:
            demo.owner_stop(Principal("untrusted", cast(Role, role)), key="forged", confirmed=True)
        assert failed.value.status == 403


def test_owner_stop_requires_explicit_confirmation_and_topup_is_tenant_only():
    demo, _ = scenario()
    with pytest.raises(AppError, match="Confirm"):
        demo.owner_stop(OWNER, key="stop", confirmed=False)
    with pytest.raises(AppError, match="Tenant"):
        demo.tenant_top_up(OWNER, key="top-up", amount_sen=100)
    assert demo.view(OWNER)["owner_stop"] is False


def test_duplicate_topup_is_exactly_once_inside_synthetic_memory_only():
    demo, _ = scenario()
    demo.tenant_top_up(TENANT, key="one", amount_sen=1000)
    before = demo.view(OWNER)
    assert demo.tenant_top_up(TENANT, key="one", amount_sen=1000) == "SIMULATED_TOP_UP_RECORDED"
    assert demo.view(OWNER) == before
    with pytest.raises(AppError) as failed:
        demo.tenant_top_up(TENANT, key="one", amount_sen=2000)
    assert failed.value.status == 409 and demo.view(OWNER) == before
    assert before["fixture_available_sen"] == 11000
    assert (
        before["reference_cycle"] == "UNAPPROVED_NOT_INFERRED" and before["credit_percent"] is None
    )


@pytest.mark.parametrize("amount", [True, False, -1, 0, 100001, 1.5, "100"])
def test_no_float_bool_or_invalid_money_in_demo(amount):
    demo, _ = scenario()
    before = demo.view(OWNER)
    with pytest.raises(ValueError):
        demo.tenant_top_up(TENANT, key="invalid", amount_sen=amount)
    assert demo.view(OWNER) == before


def test_duplicate_command_and_duplicate_ack_do_not_duplicate_effects():
    demo, _ = scenario()
    inputs(demo)
    command = demo.dispatch(OWNER, key="one", now=0)
    assert command is not None
    assert demo.dispatch(OWNER, key="one", now=1) == command
    assert demo.dispatch(OWNER, key="other-key", now=1) == command
    demo.send_attempt(command.id, now=1)
    assert demo.simulated_ack(command.id, binding="synthetic-binding", observed="ON", now=2)
    before = demo.view(OWNER)
    assert demo.simulated_ack(command.id, binding="synthetic-binding", observed="ON", now=3)
    assert demo.view(OWNER) == before


def test_clock_rollback_and_mutated_returned_views_cannot_change_model():
    demo, _ = scenario()
    demo.dispatch(OWNER, key="at-ten", now=10)
    before = demo.view(OWNER)
    with pytest.raises(ValueError):
        demo.dispatch(OWNER, key="rollback", now=9)
    copy = demo.view(OWNER)
    copy["fixture_available_sen"] = -999
    copy["history"].clear()
    copy["commands"][0]["desired"] = "OFF"
    assert demo.view(OWNER) == before
