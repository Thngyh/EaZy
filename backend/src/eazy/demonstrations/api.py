"""Owner/Tenant-authenticated, Local-opt-in namespace; no device command API."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from eazy.api import current_principal
from eazy.demonstrations.models import DemoAction, StartDemo
from eazy.demonstrations.service import ControlDemonstrations
from eazy.domain import AppError, Principal
from eazy.management.models import EntityId
from eazy.management.ports import Record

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


def service(request: Request) -> ControlDemonstrations:
    value = configured(request)
    if value is None:
        raise AppError("DEMONSTRATION_DISABLED", "Local demonstration unavailable.", 409)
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
