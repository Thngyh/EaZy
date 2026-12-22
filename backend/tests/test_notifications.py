"""Durable intent, per-recipient scope, replay, lease recovery and mock-only IO."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import timedelta
from threading import Event

import pytest
from analysis_support import NOW, seed_history
from management_support import MemoryRepository, MemoryUnit
from telemetry_support import MemoryProjection, Rig

from eazy.alerts.service import AlertService
from eazy.analysis.service import AnalysisService
from eazy.domain import AppError, Principal, Role
from eazy.notifications.service import MockDelivery, Notifications


class ProbedRepository(MemoryRepository):
    inside = False
    replay = False

    def run(self, operation):
        def wrapped(tx):
            self.inside = True
            try:
                if self.replay:
                    operation(MemoryUnit(deepcopy(self.records)))  # Explicit discarded attempt.
                return operation(tx)
            finally:
                self.inside = False

        return super().run(wrapped)


@pytest.fixture
def inbox():
    repo = ProbedRepository()
    rig = Rig(repo, MemoryProjection(), at=NOW - timedelta(days=100))
    alerts = AlertService(repo, lambda: NOW)
    from test_alerts import policy

    alerts.configure(rig.owner, rig.point["id"], policy("HIGH_POWER"))
    # Current accepted observation, after policy creation, using genuine service.
    rig.initial = NOW
    rig.accept(rig.row(power_w="360"))
    event = alerts.evaluate(rig.owner, rig.point["id"])["created"][0]
    clock = [NOW]
    service = Notifications(repo, clock=lambda: clock[0])
    return rig, service, event, clock


def first(rig, service):
    made = service.refresh(rig.owner, rig.point["id"], "RULE_ALERTS")
    assert len(made["created"]) == 1
    return made["created"][0]


def test_committed_alert_becomes_one_durable_notification_and_never_a_real_push(inbox):
    rig, service, event, _ = inbox
    before = deepcopy(rig.repo.records)
    identifier = first(rig, service)
    assert service.refresh(rig.owner, rig.point["id"], "RULE_ALERTS")["created"] == []
    row = service.list(rig.owner, rig.point["id"], 20, None)["items"][0]
    assert row["reference"] == event["id"] and row["category"] == "RULE_BASED_ALERT"
    assert row["read_at"] is None and row["delivery_status"] == "READY"
    assert row["channel"] == "MOCK_ONLY" and "recipient_uid" not in row
    delivered = service.deliver(rig.owner, rig.point["id"], identifier)
    assert delivered["delivery_status"] == "SIMULATED_DELIVERED"
    assert delivered["attempts"] == 1
    assert service.deliver(rig.owner, rig.point["id"], identifier) == delivered
    assert len(rig.records("notificationIntents")) == 1
    for key, value in before.items():
        assert rig.repo.records[key] == value
    assert {key[0] for key in set(rig.repo.records) - set(before)} == {"notificationIntents"}


def test_retried_transaction_never_repeats_delivery_and_no_external_side_effect_in_callback(inbox):
    rig, service, _, _ = inbox
    rig.repo.replay = True
    identifier = first(rig, service)
    calls = []

    class Probe(MockDelivery):
        def send(self, message_id):
            assert rig.repo.inside is False
            assert rig.records("notificationIntents")[0]["delivery_status"] == "IN_FLIGHT"
            calls.append(message_id)
            return super().send(message_id)

    service.delivery = Probe()
    assert service.deliver(rig.owner, rig.point["id"], identifier)["attempts"] == 1
    assert calls == [identifier]


def test_delivery_failure_is_persisted_backoff_enforced_and_three_attempts_bounded(inbox):
    rig, service, _, clock = inbox
    identifier = first(rig, service)
    calls = []

    class Failing(MockDelivery):
        def send(self, message_id):
            calls.append(message_id)
            raise TimeoutError("Explicit local mock failure")

    service.delivery = Failing()
    for attempt in range(1, 4):
        row = service.deliver(rig.owner, rig.point["id"], identifier)
        assert row["delivery_status"] == "FAILED" and row["attempts"] == attempt
        assert row["receipt"] is None
        if attempt < 3:
            with pytest.raises(AppError) as error:
                service.deliver(rig.owner, rig.point["id"], identifier)
            assert error.value.code == "DELIVERY_BACKOFF"
        clock[0] += timedelta(seconds=2**attempt)
    with pytest.raises(AppError) as error:
        service.deliver(rig.owner, rig.point["id"], identifier)
    assert error.value.code == "DELIVERY_EXHAUSTED" and len(calls) == 3


def test_response_loss_or_worker_crash_keeps_durable_lease_and_requires_expiry(inbox):
    rig, service, _, clock = inbox
    identifier = first(rig, service)
    calls = []

    class Lost(MockDelivery):
        def send(self, message_id):
            calls.append(message_id)
            raise RuntimeError("Explicit process-loss model after claimed intent")

    service.delivery = Lost()
    with pytest.raises(RuntimeError):
        service.deliver(rig.owner, rig.point["id"], identifier)
    assert rig.records("notificationIntents")[0]["delivery_status"] == "IN_FLIGHT"
    with pytest.raises(AppError) as error:
        service.deliver(rig.owner, rig.point["id"], identifier)
    assert error.value.code == "DELIVERY_PENDING"
    clock[0] += timedelta(seconds=31)
    service.delivery = MockDelivery()
    row = service.deliver(rig.owner, rig.point["id"], identifier)
    assert row["delivery_status"] == "SIMULATED_DELIVERED" and row["attempts"] == 2
    assert len(calls) == 1  # No claim of exactly-once external delivery after a crash.


def test_concurrent_delivery_claim_does_not_send_twice_in_one_live_lease(inbox):
    rig, service, _, _ = inbox
    identifier = first(rig, service)
    entered, finish = Event(), Event()
    calls = []

    class Waiting(MockDelivery):
        def send(self, message_id):
            calls.append(message_id)
            entered.set()
            assert finish.wait(5)
            return super().send(message_id)

    service.delivery = Waiting()
    with ThreadPoolExecutor(max_workers=2) as pool:
        request = pool.submit(service.deliver, rig.owner, rig.point["id"], identifier)
        assert entered.wait(5)
        try:
            with pytest.raises(AppError) as error:
                service.deliver(rig.owner, rig.point["id"], identifier)
            assert error.value.code == "DELIVERY_PENDING"
        finally:
            finish.set()
        assert request.result(5)["delivery_status"] == "SIMULATED_DELIVERED"
    assert calls == [identifier]


def test_read_state_is_per_recipient_and_current_tenancy_revocation_precedes_all_replays(inbox):
    rig, service, _, clock = inbox
    owner_id = first(rig, service)
    tenant = Principal("tenant-a", Role.TENANT)
    invite = rig.management.create_invite(rig.owner, rig.property["id"], 24)
    join = rig.management.submit_join(tenant, invite["code"])
    lease = rig.management.decide_join(rig.owner, join["id"], True, [], [rig.point["id"]])
    tenant_id = service.refresh(tenant, rig.point["id"], "RULE_ALERTS")["created"][0]
    assert tenant_id != owner_id
    with pytest.raises(AppError):
        service.mark_read(tenant, rig.point["id"], owner_id)
    read = service.mark_read(tenant, rig.point["id"], tenant_id)
    clock[0] += timedelta(seconds=60)
    assert service.mark_read(tenant, rig.point["id"], tenant_id)["read_at"] == read["read_at"]
    assert service.list(rig.owner, rig.point["id"], 20, None)["items"][0]["read_at"] is None
    rig.management.end_tenancy(rig.owner, lease["id"], 1, "Synthetic revocation")
    before = deepcopy(rig.repo.records)
    for operation in [
        lambda: service.refresh(tenant, rig.point["id"], "RULE_ALERTS"),
        lambda: service.list(tenant, rig.point["id"], 20, None),
        lambda: service.mark_read(tenant, rig.point["id"], tenant_id),
        lambda: service.deliver(tenant, rig.point["id"], tenant_id),
    ]:
        with pytest.raises(AppError) as error:
            operation()
        assert error.value.status == 404
    assert rig.repo.records == before


def test_scope_revocation_between_claim_and_mock_completion_is_not_a_successful_delivery(inbox):
    rig, service, _, _ = inbox
    tenant = Principal("tenant-a", Role.TENANT)
    invite = rig.management.create_invite(rig.owner, rig.property["id"], 24)
    join = rig.management.submit_join(tenant, invite["code"])
    lease = rig.management.decide_join(rig.owner, join["id"], True, [], [rig.point["id"]])
    identifier = service.refresh(tenant, rig.point["id"], "RULE_ALERTS")["created"][0]

    class Revoke(MockDelivery):
        def send(self, message_id):
            rig.management.end_tenancy(rig.owner, lease["id"], 1, "Synthetic in-flight revocation")
            return super().send(message_id)

    service.delivery = Revoke()
    with pytest.raises(AppError) as error:
        service.deliver(tenant, rig.point["id"], identifier)
    assert error.value.status == 404
    row = next(r for r in rig.records("notificationIntents") if r["id"] == identifier)
    assert row["delivery_status"] == "IN_FLIGHT" and row["receipt"] is None


def test_statistical_history_notifications_deduplicate_across_rolling_window_indices(inbox):
    rig, service, _, _ = inbox
    values = [5.0] * 70
    values[50] = 30.0
    seed_history(rig.repo, rig.point, values, now=NOW)
    analysis = AnalysisService(rig.repo, lambda: NOW)
    run = analysis.analyze(rig.owner, rig.point["id"], persist=True)
    assert len(run["anomalies"]) == 1
    first_run = service.refresh(rig.owner, rig.point["id"], "ANALYSIS")
    assert len(first_run["created"]) == 1
    new_run = {**deepcopy(run), "id": "f" * 64}
    new_run["anomalies"][0]["index"] -= 1
    rig.repo.run(lambda tx: tx.create("analysisRuns", new_run["id"], new_run))
    cursor = None
    created = []
    for _ in range(2):
        result = service.refresh(rig.owner, rig.point["id"], "ANALYSIS", cursor)
        created.extend(result["created"])
        cursor = result["next_cursor"]
    assert created == []
    rows = service.list(rig.owner, rig.point["id"], 20, None)["items"]
    assert len(rows) == 1 and rows[0]["category"] == "STATISTICAL_ANOMALY"


def test_stale_reporting_is_not_a_consumption_anomaly_and_legacy_origin_stays_unverified(inbox):
    rig, service, event, _ = inbox
    row = {**event, "rule": "STALE_REPORTING"}
    row.pop("data_origin")
    rig.repo.run(lambda tx: tx.put("alertEvents", event["id"], row))
    first(rig, service)
    notice = service.list(rig.owner, rig.point["id"], 20, None)["items"][0]
    assert notice["category"] == "DEVICE_OR_DATA_QUALITY_FAULT"
    assert notice["data_origin"] == "UNVERIFIED"


def test_reporting_recovery_requires_new_fresh_accepted_evidence_and_is_once_per_stale_episode():
    from test_alerts import policy

    rig = Rig(ProbedRepository(), MemoryProjection(), at=NOW)
    alert = AlertService(rig.repo, lambda: rig.at)
    alert.configure(rig.owner, rig.point["id"], policy("STALE_REPORTING"))
    rig.accept(rig.row())
    rig.at += timedelta(seconds=121)
    stale = alert.evaluate(rig.owner, rig.point["id"])["created"][0]
    notifications = Notifications(rig.repo, clock=lambda: rig.at)
    assert len(notifications.refresh(rig.owner, rig.point["id"], "RULE_ALERTS")["created"]) == 1
    assert notifications.refresh(rig.owner, rig.point["id"], "RULE_ALERTS")["created"] == []
    rig.accept(rig.row(1, "100.001", seconds=130))
    assert len(notifications.refresh(rig.owner, rig.point["id"], "RULE_ALERTS")["created"]) == 1
    rows = notifications.list(rig.owner, rig.point["id"], 20, None)["items"]
    recovery = next(row for row in rows if row["source"] == "REPORTING_RECOVERY")
    assert recovery["category"] == "DEVICE_OR_DATA_QUALITY_FAULT"
    assert recovery["data_origin"] == "SIMULATED"
    assert "not physical supply confirmation" in recovery["message"]
    assert recovery["reference"] != stale["id"]
    rig.accept(rig.row(2, "100.002", seconds=140))
    assert notifications.refresh(rig.owner, rig.point["id"], "RULE_ALERTS")["created"] == []


def test_reporting_recovery_does_not_treat_still_old_quarantined_or_unbound_as_online():
    from test_alerts import policy

    rig = Rig(ProbedRepository(), MemoryProjection(), at=NOW)
    alert = AlertService(rig.repo, lambda: rig.at)
    alert.configure(rig.owner, rig.point["id"], policy("STALE_REPORTING"))
    rig.accept(rig.row())
    rig.at += timedelta(seconds=121)
    stale = alert.evaluate(rig.owner, rig.point["id"])["created"][0]

    def check(tx):
        current = tx.get("monitoringPoints", rig.point["id"])
        return Notifications.recovery(tx, current, stale, rig.at)

    assert rig.repo.run(check) is None
    rig.accept(rig.row(1, "0", seconds=130))  # Quarantined decreasing counter, not recovery.
    assert rig.repo.run(check) is None
    rig.management.bind_device(rig.owner, rig.point["id"], None, rig.point["version"])
    assert rig.repo.run(check) is None
