"""Bounded per-point rule configuration and immutable detection evidence."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from eazy.management.models import Input
from eazy.telemetry.models import Number
from eazy.telemetry.sources import DataOrigin, Source

Kind = Literal["HIGH_POWER", "POWER_INCREASE", "SUSTAINED_HIGH", "STALE_REPORTING"]


class Rule(Input):
    kind: Kind
    threshold: Number = Field(gt=0, le=86400)
    duration_seconds: int = Field(default=60, ge=10, le=3600, strict=True)
    cooldown_seconds: int = Field(default=300, ge=30, le=86400, strict=True)
    enabled: bool = Field(default=True, strict=True)

    @model_validator(mode="after")
    def bounded_threshold(self) -> "Rule":
        if self.kind != "STALE_REPORTING" and self.threshold > 60000:
            raise ValueError("Electrical thresholds are at most 60000 W")
        if self.kind == "STALE_REPORTING" and self.threshold < 30:
            raise ValueError("Stale reporting thresholds are at least 30 seconds")
        return self


class ConfigureRules(Input):
    expected_version: int = Field(ge=0, strict=True)
    rules: list[Rule] = Field(max_length=4)

    @field_validator("rules")
    @classmethod
    def unique_kinds(cls, value: list[Rule]) -> list[Rule]:
        if len({rule.kind for rule in value}) != len(value):
            raise ValueError("Use at most one rule of each kind")
        return value


class RulesView(BaseModel):
    monitoring_point_id: str
    version: int
    rules: list[Rule]
    updated_at: str | None
    method: Literal["DETERMINISTIC_RULES"] = "DETERMINISTIC_RULES"


class AlertView(BaseModel):
    id: str
    monitoring_point_id: str
    binding_id: str
    rule: Kind
    rule_version: int
    duration_seconds: int
    cooldown_seconds: int
    event_at: str
    detected_at: str
    observed_value: str
    threshold: str
    unit: Literal["W", "seconds"]
    status: Literal["DETECTED"] = "DETECTED"
    category: Literal["CONSUMPTION", "CONNECTIVITY"]
    reading_id: str | None
    provenance: Source = "LOCAL_SIMULATOR"
    data_origin: DataOrigin | None = None
    quality: Literal["ACCEPTED", "MISSING_OR_STALE"]
    historical_detection_only: Literal[True] = True


class EvaluationView(BaseModel):
    monitoring_point_id: str
    created: list[AlertView]
    evidence_status: str
    evaluated_at: str
    samples_examined: int
    sample_limit: Literal[128] = 128
    delivery: Literal["IN_APP_ONLY"] = "IN_APP_ONLY"
