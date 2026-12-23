"""Local opt-in per-point inbox; explicit bounded refresh and mock delivery only."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import Field

from eazy.analysis.api import enabled
from eazy.api import current_principal
from eazy.demonstrations.api import configured as control_demo
from eazy.domain import AppError, Principal
from eazy.management.models import EntityId, Input
from eazy.management.ports import Record
from eazy.notifications.push import register_device
from eazy.notifications.service import Notifications

router = APIRouter(include_in_schema=False)
Actor = Annotated[Principal, Depends(current_principal)]


class RefreshNotifications(Input):
    source: Literal["RULE_ALERTS", "ANALYSIS", "CONTROL_DEMO"]
    cursor: EntityId | None = None


class PushPreference(Input):
    enabled: bool


class PushDevice(Input):
    token: str = Field(min_length=20, max_length=4096)
    enabled: bool


def service(request: Request) -> Notifications:
    if not enabled(request):
        raise AppError("NOTIFICATIONS_DISABLED", "Local notification inbox unavailable.", 409)
    return Notifications(request.app.state.management_repository)


Service = Annotated[Notifications, Depends(service)]


@router.get("/monitoring-points/{key}/notifications")
def inbox(
    key: EntityId,
    actor: Actor,
    notifications: Service,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    cursor: EntityId | None = None,
) -> Record:
    return notifications.list(actor, key, limit, cursor)


@router.post("/monitoring-points/{key}/notifications/refresh")
def refresh(
    key: EntityId,
    body: RefreshNotifications,
    request: Request,
    actor: Actor,
    notifications: Service,
) -> Record:
    view = None
    if body.source == "CONTROL_DEMO":
        demos = control_demo(request)
        if demos is None:
            raise AppError("DEMONSTRATION_DISABLED", "Local demonstration unavailable.", 409)
        view = demos.view(actor, key)
    return notifications.refresh(actor, key, body.source, body.cursor, demonstration=view)


@router.post("/monitoring-points/{key}/notifications/{identifier}/read")
def mark_read(key: EntityId, identifier: EntityId, body: Input, actor: Actor, s: Service) -> Record:
    return s.mark_read(actor, key, identifier)


@router.post("/monitoring-points/{key}/notifications/{identifier}/deliver-mock")
def deliver_mock(
    key: EntityId, identifier: EntityId, body: Input, actor: Actor, s: Service
) -> Record:
    return s.deliver(actor, key, identifier)


def global_service(request: Request) -> Notifications:
    config = request.app.state.settings
    if not config.simulation_profile:
        raise AppError("NOTIFICATIONS_DISABLED", "Local inbox unavailable.", 409)
    return Notifications(request.app.state.management_repository)


GlobalService = Annotated[Notifications, Depends(global_service)]


@router.get("/notifications")
def all_notifications(
    actor: Actor,
    s: GlobalService,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    cursor: EntityId | None = None,
) -> Record:
    return s.global_inbox(actor, limit, cursor)


@router.post("/notifications/{identifier}/read")
def read_notification(identifier: EntityId, body: Input, actor: Actor, s: GlobalService) -> Record:
    return s.global_read(actor, identifier)


@router.get("/notifications/push-preference")
def push_preference(actor: Actor, s: GlobalService) -> Record:
    return s.push_preference(actor)


@router.patch("/notifications/push-preference")
def update_push_preference(body: PushPreference, actor: Actor, s: GlobalService) -> Record:
    return s.push_preference(actor, body.enabled)


@router.get("/notifications/push-preview")
def push_preview(
    actor: Actor,
    s: GlobalService,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    cursor: EntityId | None = None,
) -> Record:
    return s.push_preview(actor, limit, cursor)


@router.patch("/notifications/push-device")
def push_device(request: Request, body: PushDevice, actor: Actor) -> Record:
    config = request.app.state.settings
    if not config.spark_local or not config.simulation_profile:
        raise AppError("PUSH_DISABLED", "External push is not enabled for this environment.", 409)
    register_device(request.app.state.management_repository, actor, body.token, body.enabled)
    return {"enabled": body.enabled}
