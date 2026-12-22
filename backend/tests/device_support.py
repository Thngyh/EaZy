"""Synthetic v3-format snapshots and redacted credentials for v4-A tests."""

import csv
from datetime import timedelta
from ipaddress import IPv4Address
from zoneinfo import ZoneInfo

from eazy.config import Settings
from eazy.telemetry.device_credentials import issue

PEER = IPv4Address("127.0.0.1")
URL = "/api/v1/device/telemetry"
ZONE = ZoneInfo("Asia/Kuala_Lumpur")
HEADER = (
    "Date,Time,Uptime_ms,Status,Voltage_V,Current_A,Power_W,Energy_kWh,"
    "Frequency_Hz,PowerFactor,RTC_status"
)
MEASUREMENTS = {
    "Voltage_V": "voltage_v",
    "Current_A": "current_a",
    "Power_W": "power_w",
    "Energy_kWh": "cumulative_kwh",
    "Frequency_Hz": "frequency_hz",
    "PowerFactor": "power_factor",
}


def config():
    return Settings(_env_file=None, EAZY_ENV="test", EAZY_DEVICE_TELEMETRY_ENABLED=True)


class DeviceHeaders(dict):
    def __repr__(self):
        return "<device Authorization redacted>"


def credentials(rig):
    token = issue(rig.management, rig.owner, rig.device["id"], binding(rig), binding(rig))
    return DeviceHeaders(Authorization="Bearer " + token.get_secret_value())


def binding(rig):
    return rig.point["active_binding_id"]


def batch(rig, *events, **changes):
    return {
        "schema_version": 1,
        "binding_id": binding(rig),
        "energy_epoch": binding(rig),
        "events": list(events),
        **changes,
    }


def csv_event(at, sequence, status="VALID", energy="0.123", *, clock_ok=True):
    local = at.astimezone(ZONE)
    timestamp = local.strftime("%Y-%m-%d,%H:%M:%S") if clock_ok else ","
    numbers = f"247.0,0.077,12.4,{energy},50.0,0.65" if status == "VALID" else ",,,,,"
    rtc = "OK" if clock_ok else "UNSET_OR_ERROR"
    line = f"{timestamp},{sequence * 5000},{status},{numbers},{rtc}"
    (row,) = csv.DictReader([HEADER, line])
    assert None not in row and all(value is not None for value in row.values())
    return {
        "sequence": sequence,
        "measured_at": row["Date"] + "T" + row["Time"] + "+08:00" if clock_ok else None,
        "clock_status": "RTC_OK" if clock_ok else "RTC_UNTRUSTED",
        "uptime_ms": int(row["Uptime_ms"]),
        "sensor_status": row["Status"],
        "measurements": {field: row[col] for col, field in MEASUREMENTS.items()}
        if status == "VALID"
        else None,
    }


def event(rig, sequence=0, status="VALID", energy="0.123", *, clock_ok=True, seconds=None):
    return csv_event(
        rig.initial + timedelta(seconds=sequence * 5 if seconds is None else seconds),
        sequence,
        status,
        energy,
        clock_ok=clock_ok,
    )
