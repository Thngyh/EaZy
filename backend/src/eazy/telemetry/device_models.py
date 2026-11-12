"""v3 snapshots sent by the pilot device transport."""

import re
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)

from eazy.management.models import EntityId
from eazy.telemetry.models import (
    ClockStatus,
    ElectricalMeasurements,
    Number,
    SensorStatus,
    Sequence,
)

MAX_EVENTS = 60
MAX_BODY_BYTES = 64 * 1024
MYT_TIMESTAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?\+08:00"
)


class PzemMeasurements(ElectricalMeasurements):
    voltage_v: Number = Field(ge=Decimal("80"), le=Decimal("260"))
    current_a: Number = Field(le=Decimal("100"))
    power_w: Number = Field(le=Decimal("23000"))
    frequency_hz: Number = Field(ge=Decimal("45"), le=Decimal("65"))
    power_factor: Number = Field(le=Decimal("1"))

    @field_serializer("frequency_hz", "power_factor")
    def fixed_pzem_decimal(self, value: Decimal) -> str:
        return format(value, "f")


class DeviceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    sequence: Sequence
    measured_at: datetime | None
    clock_status: ClockStatus
    uptime_ms: int = Field(strict=True, ge=0, le=2**32 - 1)
    sensor_status: SensorStatus
    measurements: PzemMeasurements | None

    @field_validator("measured_at", mode="before")
    @classmethod
    def myt_timestamp(cls, value: object) -> datetime | None:
        if value is None:
            return None
        if not isinstance(value, str) or not MYT_TIMESTAMP.fullmatch(value):
            raise ValueError("Use an explicit RFC3339 timestamp with MYT offset +08:00")
        at = datetime.fromisoformat(value)
        if not 1970 <= at.year <= 9998:
            raise ValueError("Timestamp year is outside the supported range")
        return at.astimezone(UTC)

    @model_validator(mode="after")
    def check_status(self) -> Self:
        if (self.sensor_status == "VALID") != (self.measurements is not None):
            raise ValueError("Only VALID requires measurements; other statuses require null")
        if (self.clock_status == "RTC_OK") != (self.measured_at is not None):
            raise ValueError("RTC_OK requires a timestamp; RTC_UNTRUSTED requires null")
        return self


class DeviceBatch(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_version: int = Field(strict=True, ge=1, le=1)
    binding_id: EntityId
    energy_epoch: EntityId
    events: tuple[DeviceEvent, ...] = Field(min_length=1, max_length=MAX_EVENTS)

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if any(
            a.sequence >= b.sequence for a, b in zip(self.events, self.events[1:], strict=False)
        ):
            raise ValueError("Events must have strictly increasing sequence numbers")
        return self


class DeviceAck(BaseModel):
    sequence: int
    reading_id: str
    quality: Literal[
        "ACCEPTED", "STATUS_RECORDED", "CLOCK_UNTRUSTED", "DUPLICATE", "REJECTED", "QUARANTINED"
    ]
    reason: str | None = None
    original_quality: Literal["ACCEPTED", "STATUS_RECORDED", "CLOCK_UNTRUSTED"] | None = None
    delta_kwh: str | None = None


class BatchAck(BaseModel):
    schema_version: Literal[1] = 1
    binding_id: str
    energy_epoch: str
    acks: list[DeviceAck]
    projection_status: Literal["SYNCED", "PENDING", "OBSOLETE", "UNKNOWN"]
