from decimal import Decimal

import pytest

from eazy.domain import AppError
from eazy.pricing.tariff import tnb_cost


def test_verified_eei_applies_to_all_monthly_usage():
    assert tnb_cost("240", "2026-12").components["eei_sen"] == -5880
    assert tnb_cost("200", "2026-12").amount_sen == 3886
    assert tnb_cost("200.0001", "2026-12").amount_sen == 3986
    assert tnb_cost("1000", "2026-12").components["eei_sen"] == -500
    assert tnb_cost("1000.0001", "2026-12").components["eei_sen"] == 0
    assert tnb_cost("1500", "2026-12").components["energy_sen"] == 40545
    assert tnb_cost("1500.0001", "2026-12").components["energy_sen"] == 55545


def test_month_close_protection_and_verified_december_afa():
    assert tnb_cost("900", "2026-12").amount_sen == 39087
    final = tnb_cost("900", "2026-12", close=True)
    assert final.amount_sen == 44581
    assert final.components == {
        "energy_sen": 24327,
        "capacity_sen": 4095,
        "network_sen": 11565,
        "eei_sen": -900,
        "retail_sen": 1000,
        "afa_sen": 3411,
        "kwtbb_sen": 625,
        "sst_sen": 458,
    }
    assert final.afa_rate_rm_per_kwh == "0.0379"
    protected = tnb_cost("800", "2026-12", close=True)
    assert (
        protected.components["retail_sen"]
        == protected.components["afa_sen"]
        == protected.components["sst_sen"]
        == 0
    )
    assert tnb_cost("300", "2026-12", close=True).components["kwtbb_sen"] == 0
    assert tnb_cost("300.001", "2026-12", close=True).components["kwtbb_sen"] > 0
    assert tnb_cost("446", "2025-07", close=True).amount_sen == 13562


def test_missing_monthly_afa_is_never_assumed_zero():
    assert tnb_cost("900", "2027-01").amount_sen > 0
    with pytest.raises(AppError, match="TNB_AFA_UNVERIFIED"):
        tnb_cost("900", "2027-01", close=True)
    assert tnb_cost("600", "2027-01", close=True).components["afa_sen"] == 0
    with pytest.raises(AppError, match="TNB_UNVERIFIED"):
        tnb_cost("1", "2028-01")


def test_cumulative_rounding_is_monotonic_and_itemized_totals_reconcile():
    previous = 0
    for unit in range(1000):
        quote = tnb_cost(str(Decimal(unit) / 1000), "2026-12")
        assert quote.amount_sen >= previous
        assert sum(quote.components.values()) == quote.amount_sen
        previous = quote.amount_sen
