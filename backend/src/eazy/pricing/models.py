"""Stage 5A non-posting pricing contract: fixed-point strings, no financial authority."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from eazy.management.models import EntityId, Input

Month = Annotated[str, StringConstraints(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")]
Mode = Literal["CUSTOM_FIXED_RATE", "TNB_DOMESTIC_GENERAL"]
Algorithm = Literal["custom-preview-v1", "tnb-domestic-rp4-v1"]


class PricingChange(Input):
    mode: Mode
    effective_month: Month
    expected_version: int = Field(ge=0, strict=True)
    rate_rm_per_kwh: str | None = None


class BillPaymentRequest(Input):
    bill_ids: list[EntityId] = Field(min_length=1, max_length=50)
    expected_total_sen: int = Field(gt=0, le=1_000_000_000, strict=True)
    idempotency_key: str = Field(min_length=16, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")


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
    algorithm_version: Algorithm = "custom-preview-v1"
    effective_from: str | None = None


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
    algorithm_version: Algorithm = "custom-preview-v1"
    billable_kwh: str | None = None
    billing_coverage: dict[str, str | int | bool] | None = None
    components: dict[str, int] | None = None
    tariff_evidence: dict[str, str | int | None] | None = None
    warnings: list[str]
    non_posting: Literal[True] = True
    calculated_at: str
