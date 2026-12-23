"""Real domain ingestion -> monthly aggregate -> existing balanced Demo ledger."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from decimal import ROUND_CEILING, Decimal
from uuid import uuid4

import pytest
from management_support import MemoryRepository
from telemetry_support import MemoryProjection
from test_v2_properties import OWNER, TENANT, registration

from eazy.config import Settings
from eazy.domain import AppError, Principal, Role
from eazy.management.service import ManagementService
from eazy.pricing.billing import DemoBilling
from eazy.pricing.service import PricingService
from eazy.telemetry.models import Observation
from eazy.telemetry.service import TelemetryService
from eazy.wallets.service import WalletService


class BillingRig:
    def __init__(self, configure=True, mode="CUSTOM_FIXED_RATE"):
        self.repo = MemoryRepository()
        self.at = datetime(2026, 11, 30, 4, tzinfo=UTC)
        self.clock = lambda: self.at
        self.settings = Settings(
            _env_file=None,
            EAZY_ENV="test",
            EAZY_FINANCIAL_SIMULATION=True,
            EAZY_TEST_VERIFIER_UIDS="owner-b",
        )
        self.management = ManagementService(self.repo, clock=self.clock)
        self.property = self.management.create_property(OWNER, registration())
        self.point = self.repo.run(
            lambda tx: self.management.effective_point(tx, OWNER, self.property["id"])
        )
        device = self.management.provision_local_device(
            OWNER, "Synthetic high-power meter", uuid4().hex
        )
        self.device = device
        self.point = self.management.bind_device(OWNER, self.point["id"], device["id"], 1)
        self.pricing = PricingService(self.repo, self.clock)
        if configure:
            self.configure(mode)
        self.wallets = WalletService(self.repo, self.settings, self.clock)
        self.billing = DemoBilling(self.repo, self.settings, self.clock)
        self.telemetry = TelemetryService(self.repo, MemoryProjection(), self.clock)
        self.home = self.wallets.homes(OWNER, 20, None)["items"][0]
        self.at = datetime(2026, 12, 1, 4, tzinfo=UTC)
        self.sequence = 0
        self.reading("100")

    def configure(self, mode="CUSTOM_FIXED_RATE"):
        return self.pricing.configure(
            OWNER,
            self.point["id"],
            {
                "mode": mode,
                "rate_rm_per_kwh": "0.50" if mode == "CUSTOM_FIXED_RATE" else None,
                "effective_month": "2026-12",
                "expected_version": 0,
            },
        )

    def reading(self, energy, seconds=0):
        self.at += timedelta(seconds=seconds)
        row = Observation.model_validate(
            {
                "device_id": self.device["id"],
                "monitoring_point_id": self.point["id"],
                "binding_id": self.point["active_binding_id"],
                "energy_epoch": self.point["active_binding_id"],
                "sequence": self.sequence,
                "measured_at": self.at.isoformat(),
                "voltage_v": "300",
                "current_a": "200",
                "power_w": "60000",
                "cumulative_kwh": energy,
            }
        )
        result = self.telemetry.ingest_local(OWNER, row)
        assert result["quality"] == "ACCEPTED", result
        self.sequence += 1
        self.last_energy = Decimal(energy)

    def consume(self, amount_sen):
        remaining = Decimal(amount_sen) / 50
        while remaining > 0:
            delta = min(remaining, Decimal(2))
            seconds = max(1, int((delta * 60).to_integral_value(rounding=ROUND_CEILING)))
            self.reading(str(self.last_energy + delta), seconds)
            remaining -= delta
        return self.evaluate()

    def pay(self, *bills, actor=OWNER, key=None):
        return self.billing.pay(
            actor,
            self.property["id"],
            {
                "bill_ids": [bill["id"] for bill in bills],
                "expected_total_sen": sum(bill["outstanding_sen"] for bill in bills),
                "idempotency_key": key or "billpay_" + uuid4().hex,
            },
        )

    def fund(self, amount="5.00", actor=OWNER, wallet=None):
        target = wallet or self.home
        key = "funding_" + uuid4().hex
        op = self.wallets.topup(
            actor, {"destination_wallet_id": target["id"], "amount": amount, "idempotency_key": key}
        )
        return self.wallets.decide(
            Principal("owner-b", Role.OWNER),
            op["id"],
            True,
            {"idempotency_key": key},
            lambda uid: actor.role,
        )

    def evaluate(self):
        return self.billing.evaluate(OWNER, self.property["id"])

    def ledger(self):
        rows = [v for (c, _), v in self.repo.records.items() if c == "ledgerTransactions"]
        assert all(sum(e["delta_sen"] for e in row["entries"]) == 0 for row in rows)
        return rows


def test_multi_owner_tenant_transfer_targets_only_selected_property():
    r = BillingRig()
    other = Principal("owner-b", Role.OWNER)
    second = r.management.create_property(
        other, {**registration("second_property_1001"), "name": "Apple House"}
    )
    leases = []
    for actor, prop in ((OWNER, r.property), (other, second)):
        invite = r.management.create_invite(actor, prop["id"], 24)
        request = r.management.submit_join(TENANT, invite["code"])
        leases.append(r.management.decide_join(actor, request["id"], True, [], []))
    personal = r.wallets.personal(TENANT)
    r.fund("10.00", TENANT, personal)
    homes = r.wallets.homes(TENANT, 20, None)["items"]
    assert {w["property_id"] for w in homes} == {r.property["id"], second["id"]}
    target = next(w for w in homes if w["property_id"] == second["id"])
    assert target["property_name"] == "Apple House"
    posted = r.wallets.transfer(
        TENANT,
        {
            "destination_wallet_id": target["id"],
            "amount": "5.00",
            "idempotency_key": "selected_home_000001",
        },
    )
    assert r.wallets.detail(TENANT, personal["id"])["available_sen"] == 500
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 0
    assert r.wallets.detail(other, target["id"])["available_sen"] == 500
    assert r.wallets.receipt(TENANT, posted["receipt_id"])["property_name"] == "Apple House"
    r.management.end_tenancy(other, leases[1]["id"], 1, "Tenant left")
    with pytest.raises(AppError):
        r.wallets.transfer(
            TENANT,
            {
                "destination_wallet_id": target["id"],
                "amount": "1.00",
                "idempotency_key": "selected_home_000002",
            },
        )
    assert r.wallets.detail(TENANT, r.home["id"])["available_sen"] == 0


@pytest.fixture
def billing_rig():
    return BillingRig()


def test_differential_assessment_rounding_replay_and_restart(billing_rig):
    r = billing_rig
    r.fund("10.00")
    r.reading("102", 120)
    first = r.evaluate()
    assert (first["assessed_sen"], first["collected_sen"], first["outstanding_sen"]) == (
        100,
        100,
        0,
    )
    before = len(r.ledger())
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: r.evaluate(), range(4)))
    assert all(x == first for x in results) and len(r.ledger()) == before
    r.reading("102.4", 24)
    second = DemoBilling(r.repo, r.settings, r.clock).evaluate(OWNER, r.property["id"])
    assert second["assessed_sen"] == 120
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 880
    assert len(r.ledger()) == before + 1


@pytest.mark.parametrize(
    "mode,expected", [("CUSTOM_FIXED_RATE", 100), ("TNB_DOMESTIC_GENERAL", 39)]
)
def test_first_current_month_rate_excludes_prior_usage_and_first_reading(mode, expected):
    r = BillingRig(configure=False)
    r.fund("5.00")
    r.reading("102", 120)  # previously unpriced
    r.at += timedelta(seconds=1)
    rate = r.configure(mode)
    assert rate["effective_from"] == r.at.isoformat()
    with pytest.raises(AppError, match="AWAITING_RATE_BASELINE"):
        r.evaluate()
    r.reading("103", 59)  # activation baseline excludes the crossing delta
    with pytest.raises(AppError, match="AWAITING_RATE_BASELINE"):
        r.evaluate()
    r.reading("105", 120)
    preview = r.pricing.preview(OWNER, r.point["id"], "2026-12")
    assert preview["observed_kwh"] == "5" and preview["billable_kwh"] == "2"
    assert preview["rounded_preview_sen"] == expected
    bill = r.evaluate()
    assert bill["observed_kwh"] == "2" and bill["assessed_sen"] == expected
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 500 - expected
    before = len(r.ledger())
    assert r.evaluate() == bill and len(r.ledger()) == before
    r.at = datetime(2027, 1, 1, tzinfo=UTC)
    closed = r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True)
    assert closed["assessed_sen"] == expected and closed["collected_sen"] == expected
    assert len(r.ledger()) == before


def test_partial_debt_funding_and_manual_payment_after_close(billing_rig):
    r = billing_rig
    r.fund("1.00")
    for energy in ["102", "104", "106"]:
        r.reading(energy, 120)
    bill = r.evaluate()
    assert (bill["assessed_sen"], bill["collected_sen"], bill["outstanding_sen"]) == (300, 100, 200)
    r.fund("5.00")
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 500
    assert r.billing.bill(OWNER, r.property["id"], bill["id"])["outstanding_sen"] == 200
    r.at = datetime(2027, 1, 1, tzinfo=UTC)
    closed = r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True)
    assert closed["assessed_sen"] == 300 and closed["outstanding_sen"] == 200
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 500
    assert r.pay(closed)["status"] == "posted"
    paid = r.billing.bill(OWNER, r.property["id"], bill["id"])
    assert paid["assessed_sen"] == paid["collected_sen"] == 300
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 300
    before = deepcopy(r.repo.records)
    assert (
        r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True)["outstanding_sen"] == 0
    )
    assert r.repo.records == before
    r.ledger()


def test_funding_stays_in_home_until_manual_payment(billing_rig):
    r = billing_rig
    r.reading("102", 120)
    bill = r.evaluate()
    assert bill["outstanding_sen"] == 100
    result = r.fund("1.00")
    assert result["settled_sen"] == 0
    receipt = r.wallets.receipt(OWNER, result["receipt_id"])
    assert receipt["destination_type"] == "home" and receipt["settled_sen"] == 0
    r.at = datetime(2027, 1, 1, tzinfo=UTC)
    bill = r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True)
    payment = r.pay(bill)
    assert payment["settled_sen"] == 100
    assert r.billing.bill(OWNER, r.property["id"], bill["id"])["outstanding_sen"] == 0
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 0
    r.ledger()


def test_selected_multiple_closed_bills_are_paid_atomically_from_personal_wallet(billing_rig):
    r = billing_rig
    code = r.management.create_invite(OWNER, r.property["id"], 24)["code"]
    request = r.management.submit_join(TENANT, code)
    r.management.decide_join(OWNER, request["id"], True, [], [])
    personal = r.wallets.personal(TENANT)
    r.fund("10.00", TENANT, personal)
    r.reading("102", 120)
    r.evaluate()
    r.at = datetime(2027, 1, 1, tzinfo=UTC)
    december = r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True)
    r.reading("102")  # cross-month gap is excluded, subsequent allocated usage is billable
    r.reading("106", 240)
    # A regular two-minute sample after the gap supplies a verified delta.
    r.reading("108", 120)
    r.evaluate()
    r.at = datetime(2027, 2, 1, tzinfo=UTC)
    january = r.billing.evaluate(OWNER, r.property["id"], "2027-01", close=True)
    total = december["outstanding_sen"] + january["outstanding_sen"]
    assert total == 200 and january["billing_coverage"]["has_unallocated"]
    assert r.wallets.detail(TENANT, personal["id"])["available_sen"] == 1000
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 0
    failed = r.pay(december, january, actor=OWNER)
    assert failed["status"] == "failed" and failed["settled_sen"] == 0
    assert (
        r.billing.bill(OWNER, r.property["id"], december["id"])["outstanding_sen"]
        == december["outstanding_sen"]
    )
    key = "manual_selection_" + uuid4().hex
    result = r.pay(december, january, actor=TENANT, key=key)
    assert result["status"] == "posted" and result["settled_sen"] == total
    assert r.pay(december, january, actor=TENANT, key=key) == result
    assert r.wallets.detail(TENANT, personal["id"])["available_sen"] == 1000 - total
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 0
    assert all(
        r.billing.bill(OWNER, r.property["id"], bill["id"])["outstanding_sen"] == 0
        for bill in (december, january)
    )
    with pytest.raises(AppError, match="BILL_NOT_PAYABLE"):
        r.pay(december, actor=TENANT)
    r.ledger()


def test_manual_v2_adjustment_is_disabled(billing_rig):
    r = billing_rig
    actor = Principal(OWNER.uid, Role.OWNER, int(r.at.timestamp()))
    with pytest.raises(AppError, match="ADJUSTMENT_DISABLED"):
        r.wallets.adjustment(
            actor,
            r.home["id"],
            {
                "amount": "20.00",
                "direction": "credit",
                "reason": "Removed feature",
                "idempotency_key": "disabled_adjustment_01",
            },
        )
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 0


def test_month_close_extra_tnb_charges_are_outstanding_even_with_credit():
    r = BillingRig(mode="TNB_DOMESTIC_GENERAL")
    r.fund("200.00")
    r.reading("102", 120)
    # Trusted synthetic aggregate fixture exercises a large monthly bill without
    # fabricating a physical meter measurement or a client-submitted amount.
    aggregate = next(
        row
        for (collection, _), row in r.repo.records.items()
        if collection == "usageAggregates" and row["interval"] == "month"
    )
    aggregate.update(observed_kwh="446", billable_kwh="446", revision=aggregate["revision"] + 1)
    current = r.evaluate()
    assert current["assessed_sen"] == current["collected_sen"] == 13349
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 6651
    r.at = datetime(2027, 1, 1, tzinfo=UTC)
    closed = r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True)
    assert (closed["assessed_sen"], closed["outstanding_sen"]) == (13562, 213)
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 6651
    assert r.pay(closed)["status"] == "posted"
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 6438


def test_only_verified_contained_usage_is_charged_when_gap_exists(billing_rig):
    r = billing_rig
    r.fund("5.00")
    r.reading("102", 120)
    r.reading("104", 600)
    r.reading("106", 120)
    bill = r.evaluate()
    assert bill["observed_kwh"] == "4" and bill["total_observed_kwh"] == "6"
    assert bill["billing_coverage"]["excluded_observed_kwh"] == "2"
    assert bill["billing_coverage"]["has_unallocated"]
    assert bill["assessed_sen"] == 200
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 300


def test_failed_personal_transfer_cannot_settle_any_debt(billing_rig):
    r = billing_rig
    code = r.management.create_invite(OWNER, r.property["id"], 24)["code"]
    request = r.management.submit_join(TENANT, code)
    r.management.decide_join(OWNER, request["id"], True, [], [])
    r.reading("102", 120)
    bill = r.evaluate()
    before = deepcopy(r.repo.records["billingPeriods", bill["id"]])
    with pytest.raises(AppError, match="INSUFFICIENT_FUNDS"):
        r.wallets.transfer(
            TENANT,
            {
                "destination_wallet_id": r.home["id"],
                "amount": "5.00",
                "idempotency_key": "empty_personal_transfer",
            },
        )
    assert r.repo.records["billingPeriods", bill["id"]] == before
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 0
    r.ledger()


@pytest.mark.parametrize(
    "defect",
    ["gap", "unallocated", "quarantine", "tnb", "missing_rate", "pilot", "wrong_checkpoint"],
)
def test_unverified_evidence_never_changes_balance_or_assessment(billing_rig, defect):
    r = billing_rig
    r.fund()
    r.reading("102", 120)
    aggregate = next(
        v
        for (c, _), v in r.repo.records.items()
        if c == "usageAggregates" and v["interval"] == "month"
    )
    if defect == "gap":
        aggregate["has_gaps"] = True
    elif defect == "unallocated":
        aggregate["has_unallocated"] = True
    elif defect == "quarantine":
        r.repo.records["energyEpochs", r.point["active_binding_id"]]["blocked"] = True
    elif defect == "tnb":
        next(v for (c, _), v in r.repo.records.items() if c == "rateVersions")["mode"] = (
            "TNB_DOMESTIC_GENERAL"
        )
    elif defect == "missing_rate":
        next(v for (c, _), v in r.repo.records.items() if c == "rateVersions")[
            "effective_month"
        ] = "2027-01"
    elif defect == "pilot":
        r.repo.records["deviceBindings", r.point["active_binding_id"]]["telemetry_source"] = (
            "PZEM_PILOT"
        )
    else:
        r.repo.records["acceptedReadings", aggregate["last_checkpoint_id"]]["binding_id"] = "wrong"
    wallet_before = deepcopy(r.repo.records["wallets", r.home["id"]])
    before = len(r.ledger())
    with pytest.raises(AppError):
        r.evaluate()
    assert r.repo.records["wallets", r.home["id"]] == wallet_before
    assert len(r.ledger()) == before
    assert not any(c == "billingPeriods" for c, _ in r.repo.records)


def test_deadline_is_persisted_and_exact_boundary_is_not_overdue(billing_rig):
    r = billing_rig
    r.reading("102", 120)
    r.at = datetime(2027, 1, 1, tzinfo=UTC)
    bill = r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True)
    due = datetime.fromisoformat(bill["due_at"])
    assert due == r.at + timedelta(days=7)
    r.at = due
    assert not r.billing.bill(OWNER, r.property["id"], bill["id"])["overdue"]
    r.at += timedelta(microseconds=1)
    assert r.billing.bill(OWNER, r.property["id"], bill["id"])["overdue"]
    assert (
        r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True)["due_at"]
        == bill["due_at"]
    )


def test_no_owner_personal_and_no_future_rate_backdating(billing_rig):
    r = billing_rig
    with pytest.raises(AppError, match="TENANT_REQUIRED"):
        r.wallets.personal(OWNER)
    with pytest.raises(AppError, match="TENANT_REQUIRED"):
        r.wallets.transfer(OWNER, {})
    with pytest.raises(AppError, match="INVALID_EFFECTIVE_MONTH"):
        r.pricing.configure(
            OWNER,
            r.point["id"],
            {
                "mode": "CUSTOM_FIXED_RATE",
                "rate_rm_per_kwh": "0.50",
                "effective_month": "2026-12",
                "expected_version": 1,
            },
        )


def test_cumulative_tiny_intervals_round_once(billing_rig):
    r = billing_rig
    r.fund("1.00")
    balances = []
    for energy in ["100.004", "100.008", "100.012", "100.016", "100.020"]:
        r.reading(energy, 1)
        result = r.evaluate()
        balances.append(result["assessed_sen"])
    assert balances == [0, 0, 1, 1, 1]
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 99
    assert len(r.ledger()) == 2


def test_simple_same_period_overassessment_refund_closes_once(billing_rig):
    # Trusted revised aggregate is synthetic evidence, never a user-controlled total.
    r = billing_rig
    r.fund("5.00")
    r.reading("102", 120)
    first = r.evaluate()
    aggregate_key = next(
        k
        for k, row in r.repo.records.items()
        if k[0] == "usageAggregates" and row["interval"] == "month"
    )
    aggregate = r.repo.records[aggregate_key]
    r.repo.records[aggregate_key] = {
        **aggregate,
        "observed_kwh": "1",
        "billable_kwh": "1",
        "revision": aggregate["revision"] + 1,
    }
    r.at = datetime(2027, 1, 1, tzinfo=UTC)
    result = r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True)
    assert first["assessed_sen"] == 100
    assert (result["assessed_sen"], result["collected_sen"], result["outstanding_sen"]) == (
        50,
        50,
        0,
    )
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == 450
    count = len(r.ledger())
    assert r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True) == result
    assert len(r.ledger()) == count == 3


def test_bill_payment_evidence_is_scoped_and_immutable(billing_rig):
    r = billing_rig
    r.reading("102", 120)
    bill = r.evaluate()
    code = r.management.create_invite(OWNER, r.property["id"], 24)["code"]
    request = r.management.submit_join(TENANT, code)
    r.management.decide_join(OWNER, request["id"], True, [], [])
    r.fund("1.00")
    r.at = datetime(2027, 1, 1, tzinfo=UTC)
    bill = r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True)
    r.pay(bill)
    owner_detail = r.billing.bill(OWNER, r.property["id"], bill["id"])
    tenant_detail = r.billing.bill(TENANT, r.property["id"], bill["id"])
    assert owner_detail["applied_pricing"]["rate_rm_per_kwh"] == "0.50"
    assert sum(x["amount_sen"] for x in owner_detail["settlements"]) == 100
    assert tenant_detail["settlements"] == [] and tenant_detail["settlements_incomplete"]
    assert tenant_detail["collected_sen"] == 100
    row = next(v for (c, _), v in r.repo.records.items() if c == "billingSettlements")
    with pytest.raises(AppError, match="IMMUTABLE_RECORD"):
        r.repo.run(lambda tx: tx.put("billingSettlements", row["id"], row))


def test_missing_afa_keeps_prior_month_open_without_duplicate_debits():
    r = BillingRig(mode="TNB_DOMESTIC_GENERAL")
    r.fund("1000.00")
    r.reading("102", 120)
    r.evaluate()
    r.at = datetime(2027, 1, 1, tzinfo=UTC)
    december = r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True)
    assert december["assessed_sen"] == december["collected_sen"] == 39

    r.reading("102")
    r.reading("104", 120)
    # A trusted synthetic aggregate exercises the first month with no verified AFA.
    aggregate = next(
        row
        for (collection, _), row in r.repo.records.items()
        if collection == "usageAggregates"
        and row["interval"] == "month"
        and row["local_label"] == "2027-01"
    )
    aggregate.update(observed_kwh="900", billable_kwh="900", revision=aggregate["revision"] + 1)
    january = r.evaluate()
    assert january["assessed_sen"] == january["collected_sen"] == 39087
    assert january["outstanding_sen"] == 0
    r.at = datetime(2027, 2, 1, tzinfo=UTC)

    before_wallet = r.wallets.detail(OWNER, r.home["id"])
    before_ledger = deepcopy(r.ledger())
    before_period = deepcopy(r.repo.records["billingPeriods", january["id"]])
    for _ in range(2):
        with pytest.raises(AppError, match="TNB_AFA_UNVERIFIED"):
            r.billing.evaluate(OWNER, r.property["id"], "2027-01", close=True)
        assert r.wallets.detail(OWNER, r.home["id"]) == before_wallet
        assert r.ledger() == before_ledger
        assert r.repo.records["billingPeriods", january["id"]] == before_period
        assert ("billClosures", january["id"]) not in r.repo.records

    # A blocked prior close must not prevent valid February usage from being assessed.
    r.reading("104")
    r.reading("106", 120)
    february = r.evaluate()
    assert february["period_key"] == "2027-02"
    assert february["assessed_sen"] == february["collected_sen"] == 39
    assert r.wallets.detail(OWNER, r.home["id"])["available_sen"] == (
        before_wallet["available_sen"] - 39
    )
    assert r.repo.records["billingPeriods", january["id"]] == before_period
    assert r.billing.evaluate(OWNER, r.property["id"], "2026-12", close=True) == december
    r.ledger()
