"""Strict device-only v4-A request contracts; no monetary or power authority."""

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from eazy.management.models import EntityId
from eazy.telemetry.models import Number


class DeviceMeasurement(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    voltage_v: Number = Field(le=300)
    current_a: Number = Field(le=200)
    power_w: Number = Field(le=60000)
    cumulative_kwh: Number = Field(le=999999999999)
    frequency_hz: Number = Field(ge=45, le=65)
    power_factor: Number = Field(ge=0, le=1)


class DeviceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    sequence: int = Field(strict=True, ge=0, le=9007199254740991)
    measured_at: str | None
    clock_status: Literal["RTC_OK", "RTC_INVALID"]
    uptime_ms: int = Field(strict=True, ge=0, le=18446744073709551615)
    sensor_status: Literal["VALID", "WARMUP", "INVALID", "NO_DATA"]
    measurements: DeviceMeasurement | None

    @model_validator(mode="after")
    def consistent(self) -> "DeviceEvent":
        if self.measured_at is not None:
            if not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})",
                self.measured_at,
            ):
                raise ValueError("A zoned RFC 3339 timestamp is required")
            parsed = datetime.fromisoformat(self.measured_at)
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError("A timezone offset is required")
        if self.clock_status == "RTC_OK" and self.measured_at is None:
            raise ValueError("RTC_OK requires a timestamp")
        if self.clock_status == "RTC_INVALID" and self.measured_at is not None:
            raise ValueError("RTC_INVALID must not assert a measurement timestamp")
        if self.sensor_status == "VALID":
            if self.clock_status != "RTC_OK" or self.measurements is None:
                raise ValueError("VALID requires trusted time and all measurements")
        elif self.measurements is not None:
            raise ValueError("Non-VALID states must not contain measurements")
        return self


class DeviceBatch(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_version: Literal[1]
    binding_id: EntityId
    energy_epoch: EntityId
    events: list[DeviceEvent] = Field(min_length=1, max_length=60)

    @model_validator(mode="after")
    def chronological_sequence(self) -> "DeviceBatch":
        if any(a.sequence >= b.sequence for a, b in zip(self.events, self.events[1:])):
            raise ValueError("Events must have increasing sequence")
        return self


class CredentialIssue(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    device_id: EntityId
