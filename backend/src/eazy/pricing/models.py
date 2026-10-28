"""Stage 5A non-posting pricing contract: fixed-point strings, no financial authority."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from eazy.management.models import EntityId, Input

Month = Annotated[str, StringConstraints(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")]
Mode = Literal["CUSTOM_FIXED_RATE", "TNB_DOMESTIC_GENERAL"]


class PricingChange(Input):
    mode: Mode
    effective_month: Month
    expected_version: int = Field(ge=0, strict=True)
    rate_rm_per_kwh: str | None = None


class RateEvidence(BaseModel):
    id: str
    monitoring_point_id: EntityId
    mode: Mode
    effective_month: str
    rate_rm_per_kwh: str | None
    version: int
    supersedes_id: str | None
    created_at: str
    created_by: str
    algorithm_version: Literal["custom-preview-v1"] = "custom-preview-v1"


class PricingView(BaseModel):
    monitoring_point_id: EntityId
    version: int
    active: RateEvidence | None
    scheduled: RateEvidence | None
    history: list[RateEvidence]
    non_posting: Literal[True] = True


class PreviewView(BaseModel):
    monitoring_point_id: EntityId
    period_key: str
    interval_start: str
    interval_end: str
    calculation_availability: str
    usage_completeness: Literal["PARTIAL", "UNKNOWN"]
    observed_kwh: str | None
    unrounded_cost_rm: str | None
    rounded_preview_sen: int | None
    rate_version_id: str | None
    aggregate_id: str | None
    aggregate_revision: int | None
    algorithm_version: Literal["custom-preview-v1"] = "custom-preview-v1"
    warnings: list[str]
    non_posting: Literal[True] = True
    calculated_at: str
