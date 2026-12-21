from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints, field_validator

EntityId = Annotated[str, StringConstraints(pattern=r"^(?:[a-f0-9]{32}|[a-f0-9]{64})$")]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="after")
    @classmethod
    def no_control_characters(cls, value: object) -> object:
        if isinstance(value, str) and any(ord(c) < 32 or ord(c) == 127 for c in value):
            raise ValueError("Control characters are not permitted")
        return value


class PropertyCreate(Input):
    name: Name
    address: Description = ""
    description: Description = ""


class PropertyRegistration(PropertyCreate):
    usage: Literal["SELF_USE", "RENTAL"]
    billing_mode: Literal["MONITORING_ONLY", "PREPAID"]
    idempotency_key: str = Field(min_length=16, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")


class PropertyEdit(PropertyCreate):
    expected_version: int = Field(ge=1, strict=True)
    usage: Literal["SELF_USE", "RENTAL"] | None = None
    billing_mode: Literal["MONITORING_ONLY", "PREPAID"] | None = None


class UnitCreate(Input):
    name: Name
    description: Description = ""


class UnitEdit(UnitCreate):
    expected_version: int = Field(ge=1, strict=True)


class PointCreate(UnitCreate):
    unit_id: EntityId | None = None
    prepaid_enabled: bool = Field(default=False, strict=True)


class PointEdit(PointCreate):
    expected_version: int = Field(ge=1, strict=True)


class VersionInput(Input):
    expected_version: int = Field(ge=1, strict=True)


class DeviceEdit(VersionInput):
    name: Name


class InviteCreate(Input):
    valid_hours: int = Field(default=24, ge=1, le=168, strict=True)


class JoinCreate(Input):
    code: SecretStr = Field(min_length=32, max_length=64)


class ApproveJoin(Input):
    unit_ids: list[EntityId] = Field(default_factory=list, max_length=50)
    monitoring_point_ids: list[EntityId] = Field(default_factory=list, max_length=50)

    @field_validator("unit_ids", "monitoring_point_ids")
    @classmethod
    def distinct_ids(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("Duplicate scope IDs are not permitted")
        return sorted(value)


class EndTenancy(VersionInput):
    reason: Description = ""


class AssignDevice(VersionInput):
    device_id: EntityId


class Entity(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    owner_uid: str
    version: int
    created_at: str
    updated_at: str


class PropertyView(Entity):
    name: str
    address: str
    description: str
    timezone: Literal["Asia/Kuala_Lumpur"]
    schema_version: int = 1
    usage: Literal["SELF_USE", "RENTAL"] | None = None
    billing_mode: Literal["MONITORING_ONLY", "PREPAID"] | None = None
    monitoring_point_id: str | None = None
    lifecycle: Literal["ACTIVE", "REMOVED"] = "ACTIVE"


class ArchivedPropertyView(PropertyView):
    removed_at: str
    home_wallet_id: str | None = None
    retained_balance_sen: int | None = None


class PropertyDeletionStatus(BaseModel):
    property_id: str
    property_version: int
    can_delete: bool
    code: Literal[
        "DELETION_POLICY_REQUIRED", "LEGACY_REVIEW_REQUIRED", "READY", "DEPENDENCIES_PRESENT"
    ]
    message: str
    dependencies: dict[str, bool]
    financial_records: bool | None


class UnitView(Entity):
    property_id: str
    name: str
    description: str


class PointView(UnitView):
    unit_id: str | None
    prepaid_enabled: bool
    active_binding_id: str | None
    coverage_status: Literal["UNVERIFIED"]


class DeviceView(Entity):
    name: str
    provisioning_status: Literal["LOCAL_TEST_ONLY"]
    control_capable: Literal[False]
    active_binding_id: str | None


class BindingView(Entity):
    property_id: str
    monitoring_point_id: str
    device_id: str
    status: Literal["ACTIVE", "ENDED"]
    valid_from: str
    valid_to: str | None
    energy_epoch: str


class InviteView(Entity):
    property_id: str
    status: Literal["ACTIVE", "REVOKED"]
    expires_at: str


class InviteCreated(InviteView):
    code: str = Field(repr=False)


class JoinView(Entity):
    property_id: str
    tenant_uid: str
    status: Literal["PENDING", "APPROVED", "REJECTED"]
    tenancy_id: str | None


class TenancyView(Entity):
    property_id: str
    tenant_uid: str
    status: Literal["ACTIVE", "ENDED"]
    unit_ids: list[str]
    monitoring_point_ids: list[str]
    auth_version: int
    ended_at: str | None


class Page[T](BaseModel):
    items: list[T]
    next_cursor: str | None = None
