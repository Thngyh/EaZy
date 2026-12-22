"""Owner/Tenant-authenticated, Local-opt-in namespace; no device command API."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import Field

from eazy.api import current_principal
from eazy.demonstrations.models import DemoAction, StartDemo
from eazy.demonstrations.service import ControlDemonstrations
from eazy.demonstrations.supply import SupplyPolicy
from eazy.domain import AppError, Principal
from eazy.management.models import EntityId, Input, Name
from eazy.management.ports import Record, UnitOfWork

# Local-only experimental routes are not part of the shared Local/Staging API
# contract. Keep the existing programmatic schema identical across profiles.
router = APIRouter(include_in_schema=False)
capabilities_router = APIRouter(include_in_schema=False)
Actor = Annotated[Principal, Depends(current_principal)]


@capabilities_router.get("/demonstrations/capabilities")
def capabilities(request: Request, _actor: Actor) -> Record:
    return {
        "control_demo": configured(request) is not None,
        "mode": "SYNTHETIC_NON_POSTING",
        "physical_control": False,
        "stage5b_posting": False,
    }


def configured(request: Request) -> ControlDemonstrations | None:
    config = request.app.state.settings
    if (
        config.control_demo_enabled is not True
        or config.environment not in {"development", "test"}
        or not config.use_emulators
        or config.project_id != "demo-eazy-local"
    ):
        return None
    try:
        config.validate_profile()
    except ValueError:
        return None
    value = getattr(request.app.state, "control_demonstrations", None)
    if not isinstance(value, ControlDemonstrations):
        return None
    return value


def service(request: Request, actor: Actor) -> ControlDemonstrations:
    value = configured(request)
    if value is None:
        raise AppError("DEMONSTRATION_DISABLED", "Local demonstration unavailable.", 409)
    key = request.path_params.get("key")
    if key:
        from eazy.management.service import ManagementService

        management = ManagementService(value.repository)

        def scope(tx: UnitOfWork) -> Record:
            point = management.authorized(tx, actor, "monitoring_point", key)
            return management.property(tx, actor, point["property_id"])

        prop = value.repository.run(scope)
        if prop.get("schema_version") == 2:
            raise AppError(
                "LEGACY_DEMO_RETIRED", "Use the Property Home Wallet supply controls.", 409
            )
    return value


Service = Annotated[ControlDemonstrations, Depends(service)]


@router.get("/monitoring-points/{key}/demonstrations/control")
def view(key: EntityId, actor: Actor, demos: Service) -> Record:
    return demos.view(actor, key)


@router.post("/monitoring-points/{key}/demonstrations/control")
def start(key: EntityId, body: StartDemo, actor: Actor, demos: Service) -> Record:
    return demos.start(actor, key, body)


@router.post("/monitoring-points/{key}/demonstrations/control/actions")
def action(key: EntityId, body: DemoAction, actor: Actor, demos: Service) -> Record:
    return demos.act(actor, key, body)


class SupplyAction(Input):
    action: Literal["STOP", "RESTORE"]
    idempotency_key: str = Field(min_length=16, max_length=128)
    reason: Name
    confirmed: bool = Field(strict=True)


def supply_service(request: Request) -> SupplyPolicy:
    return SupplyPolicy(request.app.state.management_repository, request.app.state.settings)


SupplyService = Annotated[SupplyPolicy, Depends(supply_service)]


@router.get("/properties/{key}/supply")
def property_supply(key: EntityId, actor: Actor, s: SupplyService) -> Record:
    return s.view(actor, key)


@router.post("/properties/{key}/supply/evaluate")
def evaluate_supply(key: EntityId, body: Input, actor: Actor, s: SupplyService) -> Record:
    return s.evaluate(actor, key)


@router.post("/properties/{key}/supply/actions")
def supply_action(key: EntityId, body: SupplyAction, actor: Actor, s: SupplyService) -> Record:
    return s.evaluate(
        actor,
        key,
        action=body.action,
        token=body.idempotency_key,
        reason=body.reason,
        confirmed=body.confirmed,
    )
