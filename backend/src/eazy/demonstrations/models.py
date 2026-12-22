"""Strict inputs for synthetic scenarios; no arbitrary credit/policy/device input."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from eazy.management.models import EntityId

OperationKey = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{32,64}$")]

Scenario = Literal["POSITIVE_CREDIT", "ZERO_UNRESOLVED", "ZERO_FIXTURE_EVALUATED", "SAFETY_LOCKED"]
Action = Literal[
    "OWNER_STOP",
    "OWNER_RESTORE",
    "TENANT_TOP_UP",
    "SIMULATE_CONNECT",
    "SIMULATE_DISCONNECT",
    "QUEUE_COMMAND",
    "DELIVER_COMMAND",
    "ACK_COMMAND",
    "EXPIRE_COMMAND",
]


class StartDemo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario: Scenario
    operation_key: OperationKey
    expected_session_id: EntityId | None = None
    confirmed: bool = Field(strict=True)

    @model_validator(mode="after")
    def explicit_start_confirmation(self) -> Self:
        if self.confirmed is not True:
            raise ValueError("Explicit new synthetic scenario confirmation required")
        return self


class DemoAction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: EntityId
    operation_key: OperationKey
    action: Action
    amount_sen: int | None = Field(None, strict=True, ge=1, le=100_000)
    confirmed: bool = Field(False, strict=True)

    @model_validator(mode="after")
    def action_fields(self) -> Self:
        if (self.action == "TENANT_TOP_UP") != (self.amount_sen is not None):
            raise ValueError("Only a simulated top-up requires an amount")
        if self.action in {"OWNER_STOP", "OWNER_RESTORE"} and not self.confirmed:
            raise ValueError("Explicit simulated Stop/Restore confirmation required")
        if self.action not in {"OWNER_STOP", "OWNER_RESTORE"} and self.confirmed:
            raise ValueError("Confirmation belongs only to simulated Stop/Restore")
        return self
