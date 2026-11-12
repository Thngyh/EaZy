"""Wire contract: decimal strings and explicit units, never authoritative floats."""

import re
from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
)

from eazy.management.models import EntityId


def decimal_text(value: object) -> Decimal:
    # Bounded fixed-point input also prevents exponent/precision resource abuse.
    if not isinstance(value, str) or not re.fullmatch(
        r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,9})?", value
    ):
        raise ValueError("Expected a nonnegative fixed-point decimal string (up to 9 places)")
    return Decimal(value)


Number = Annotated[Decimal, BeforeValidator(decimal_text)]
Interval = Literal["hour", "day", "month"]


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    device_id: EntityId
    monitoring_point_id: EntityId
    binding_id: EntityId
    energy_epoch: EntityId
    sequence: int = Field(strict=True, ge=0, le=9007199254740991)
    measured_at: datetime
    voltage_v: Number = Field(le=Decimal("300"))
    current_a: Number = Field(le=Decimal("200"))
    power_w: Number = Field(le=Decimal("60000"))
    cumulative_kwh: Number = Field(le=Decimal("999999999999"))
    units: Literal["V,A,W,kWh"] = "V,A,W,kWh"
    connectivity: Literal["ONLINE"] = "ONLINE"

    @field_serializer("voltage_v", "current_a", "power_w", "cumulative_kwh")
    def fixed_decimal(self, value: Decimal) -> str:
        return format(value, "f")

    @field_validator("measured_at", mode="before")
    @classmethod
    def timestamp_format(cls, value: object) -> object:
        if not isinstance(value, (str, datetime)):
            raise ValueError("An explicit ISO timestamp is required")
        return value

    @field_validator("measured_at")
    @classmethod
    def utc_timestamp(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timestamp must contain a timezone")
        return value.astimezone(UTC)


class ReadingView(BaseModel):
    id: str
    monitoring_point_id: str
    device_id: str
    binding_id: str
    energy_epoch: str
    sequence: int
    measured_at: str
    received_at: str
    voltage_v: str
    current_a: str
    power_w: str
    cumulative_kwh: str
    quality: Literal["ACCEPTED"]
    flags: list[str]
    provenance: Literal["LOCAL_SIMULATOR", "DEVICE_LAN"]
    units: Literal["V,A,W,kWh"]


class LiveView(BaseModel):
    monitoring_point_id: str
    name: str
    device_label: str | None
    active_binding_id: str | None
    latest: ReadingView | None
    freshness: Literal["FRESH", "STALE", "UNKNOWN"]
    age_seconds: int | None
    quality: Literal["ACCEPTED", "QUARANTINED", "UNKNOWN"]
    projection_status: Literal["SYNCED", "PENDING", "UNAVAILABLE", "UNKNOWN"]
    supply_state: Literal["UNKNOWN"] = "UNKNOWN"
    coverage_status: Literal["UNVERIFIED"] = "UNVERIFIED"
    safely_additive: Literal[False] = False
    simulation: bool = True
    sensor_status: Literal["VALID", "WARMUP", "INVALID", "NO_DATA"] | None = None
    sensor_status_at: str | None = None
    sensor_clock_status: Literal["RTC_OK", "RTC_INVALID"] | None = None
    server_at: str


class AggregateView(BaseModel):
    id: str
    monitoring_point_id: str
    interval: Interval
    interval_start: str
    interval_end: str
    local_label: str
    observed_kwh: str
    quality: Literal["PARTIAL"]
    complete: Literal[False]
    has_unallocated: bool
    has_gaps: bool
    baseline_count: int
    delta_count: int
    revision: int
    last_checkpoint_id: str
    policy_version: str
    updated_at: str


class UsageView(BaseModel):
    monitoring_point_id: str
    interval: Interval
    timezone: Literal["Asia/Kuala_Lumpur"] = "Asia/Kuala_Lumpur"
    unit: Literal["kWh"] = "kWh"
    items: list[AggregateView]
    next_cursor: str | None
    quality: Literal["PARTIAL_OR_UNKNOWN"] = "PARTIAL_OR_UNKNOWN"
    has_quarantined_epochs: bool
    empty_intervals: Literal["UNKNOWN_NOT_ZERO"] = "UNKNOWN_NOT_ZERO"
    safely_additive: Literal[False] = False
    coverage_status: Literal["UNVERIFIED"] = "UNVERIFIED"
    simulation: Literal[True] = True
