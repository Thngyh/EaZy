"""Deterministic synthetic observations; interval is a simulator setting only."""

from datetime import datetime, timedelta
from decimal import Decimal, localcontext

SCENARIOS = (
    "normal",
    "increasing",
    "reduced",
    "zero",
    "stops",
    "duplicate",
    "out-of-order",
    "counter-reset",
    "replacement",
    "invalid",
    "network-retry",
    "boundaries",
)


def fixtures(
    scenario: str,
    *,
    device_id: str,
    point_id: str,
    binding_id: str,
    start: datetime,
    interval_seconds: int = 60,
    count: int = 4,
    sequence_start: int = 0,
    baseline_kwh: str = "100",
    replacement_device_id: str | None = None,
    replacement_binding_id: str | None = None,
) -> list[dict[str, object]]:
    if (
        scenario not in SCENARIOS
        or not 1 <= interval_seconds <= 86400
        or not 1 <= count <= 1000
    ):
        raise ValueError("Invalid bounded simulator settings")
    energy = Decimal(baseline_kwh)
    rows: list[dict[str, object]] = []
    for index in range(count):
        power = Decimal(360)
        if scenario == "increasing":
            power *= index + 1
        if scenario == "reduced":
            power = Decimal(360) / (index + 1)
        if scenario == "zero":
            power = Decimal(0)
        with localcontext() as context:
            context.prec = 50
            if index:
                energy += power * Decimal(interval_seconds) / Decimal(3600000)
            at = start + timedelta(seconds=index * interval_seconds)
            rows.append(
                {
                    "device_id": device_id,
                    "monitoring_point_id": point_id,
                    "binding_id": binding_id,
                    "energy_epoch": binding_id,
                    "sequence": sequence_start + index,
                    "measured_at": at.isoformat(),
                    "voltage_v": "240",
                    "current_a": format(
                        (power / 240).quantize(Decimal("0.000000001")), "f"
                    ),
                    "power_w": format(power.quantize(Decimal("0.000000001")), "f"),
                    "cumulative_kwh": format(
                        energy.quantize(Decimal("0.000000001")), "f"
                    ),
                    "units": "V,A,W,kWh",
                    "connectivity": "ONLINE",
                }
            )
    if scenario in {"duplicate", "network-retry"}:
        rows.insert(1, dict(rows[0]))
    elif scenario == "out-of-order" and len(rows) >= 3:
        rows[1], rows[2] = rows[2], rows[1]
    elif scenario == "counter-reset" and len(rows) >= 2:
        rows[1]["cumulative_kwh"] = "0"
    elif scenario == "invalid":
        rows[-1]["voltage_v"] = "NaN"
    elif scenario == "stops":
        return rows[:1]  # Silence, not an OFF or fabricated zero reading.
    elif scenario == "replacement":
        if not replacement_device_id or not replacement_binding_id:
            raise ValueError(
                "Replacement fixtures require explicit new device/binding identities"
            )
        for row in rows[len(rows) // 2 :]:
            row.update(
                {
                    "device_id": replacement_device_id,
                    "binding_id": replacement_binding_id,
                    "energy_epoch": replacement_binding_id,
                    "cumulative_kwh": "900",
                }
            )
    return rows
