"""Verified RP4 Domestic General rates, independent EaZy calendar-month billing."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, localcontext

from eazy.domain import AppError

TNB_ALGORITHM = "tnb-domestic-rp4-v1"
FIRST_MONTH, LAST_MONTH = "2025-07", "2027-12"
BASE_SOURCE = "https://myenergystats.st.gov.my/documents/d/guest/tariff-tnb-pdf-1"
EEI_SOURCE = (
    "https://www.st.gov.my/sites/default/files/2026-10/Q19---Insentif-cekap-tenaga-%28Final%29.pdf"
)
AFA_NOTICE = (
    "https://www.st.gov.my/sites/default/files/2026-12/Notis-Kadar-AFA-bagi-Bulan-Disember-2026.pdf"
)
PROTECTION_SOURCE = "https://www.tnb.com.my/announcements/peningkatan-aras-perlindungan-hingga-800kwj-pelanggan-terima-kredit-pro-rat"
KWTBB_SOURCE = "https://www.tnb.com.my/kumpulan-wang-tenaga-boleh-baharu-kwtbb"
SST_SOURCE = "https://mysst.customs.gov.my/assets/document/Industry%20Guides/GI/PERKHIDMATAN%20PENGHANTARAN%20DAN%20PENGAGIHAN%20ELEKTRIK%2027022024.pdf"
EEI = tuple(
    (limit, Decimal(rate))
    for limit, rate in (
        (200, "0.250"),
        (250, "0.245"),
        (300, "0.225"),
        (350, "0.210"),
        (400, "0.170"),
        (450, "0.145"),
        (500, "0.120"),
        (550, "0.105"),
        (600, "0.090"),
        (650, "0.075"),
        (700, "0.055"),
        (750, "0.045"),
        (800, "0.040"),
        (850, "0.025"),
        (900, "0.010"),
        (1000, "0.005"),
    )
)
# ST's 1 December 2026 notice explicitly publishes both rates. Extend only
# with a dated authoritative notice; never carry a rate into another month.
AFA = {"2026-11": Decimal("0.0360"), "2026-12": Decimal("0.0379")}


@dataclass(frozen=True)
class TnbQuote:
    unrounded_rm: str
    amount_sen: int
    components: dict[str, int]
    protection_kwh: int
    afa_rate_rm_per_kwh: str | None


def sen(amount: Decimal) -> int:
    return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def tnb_cost(usage: str, month: str, *, close: bool = False) -> TnbQuote:
    if not FIRST_MONTH <= month <= LAST_MONTH:
        raise AppError("TNB_UNVERIFIED", "TNB tariff is unavailable for this period.", 409)
    with localcontext() as ctx:
        ctx.prec = 50
        energy = Decimal(usage)
        if not energy.is_finite() or not Decimal(0) <= energy <= Decimal("1000000000"):
            raise AppError("INVALID_USAGE", "Validated bounded usage is required.", 422)
        energy_rate = Decimal("0.2703") if energy <= 1500 else Decimal("0.3703")
        eei_rate = next((rate for limit, rate in EEI if energy <= limit), Decimal(0))
        raw = {
            "energy_sen": energy * energy_rate,
            "capacity_sen": energy * Decimal("0.0455"),
            "network_sen": energy * Decimal("0.1285"),
            "eei_sen": -energy * eei_rate,
        }
        base = sum(raw.values(), Decimal(0))
        protection = 800 if "2026-09" <= month <= "2026-12" else 600
        afa_rate = None
        if close:
            afa, retail, sst = Decimal(0), Decimal(0), Decimal(0)
            if energy > protection:
                afa_rate = AFA.get(month)
                if afa_rate is None:
                    raise AppError(
                        "TNB_AFA_UNVERIFIED", "Monthly AFA evidence is unavailable.", 409
                    )
                afa = energy * afa_rate
                retail = Decimal("10")
                # Taxable usage above the exemption plus the applicable retail fee.
                taxable = (energy - protection) * (
                    energy_rate + Decimal("0.174") - eei_rate + afa_rate
                )
                sst = (taxable + retail) * Decimal("0.08")
            raw.update(
                retail_sen=retail,
                afa_sen=afa,
                kwtbb_sen=base * Decimal("0.016") if energy > 300 else Decimal(0),
                sst_sen=sst,
            )
        total = sum(raw.values(), Decimal(0))
        amount = sen(total)
        components = {key: sen(value) for key, value in raw.items()}
        rounding = amount - sum(components.values())
        if rounding:
            components["rounding_sen"] = rounding
        return TnbQuote(
            format(total.normalize(), "f"),
            amount,
            components,
            protection,
            str(afa_rate) if afa_rate is not None else None,
        )
