"""Scoped in-app alert reads, explicit bounded evaluation and Owner configuration."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from eazy.alerts.models import AlertView, ConfigureRules, EvaluationView, RulesView
from eazy.alerts.service import AlertService
from eazy.api import current_principal
from eazy.domain import AppError, Principal
from eazy.management.models import EntityId, Input, Page
from eazy.management.ports import Record

router = APIRouter()
Actor = Annotated[Principal, Depends(current_principal)]


def service(request: Request) -> AlertService:
    config = request.app.state.settings
    if config.is_staging and not config.simulation_profile:
        raise AppError("ALERTS_LOCAL_ONLY", "Rule detection awaits cloud acceptance approval.", 403)
    return AlertService(request.app.state.management_repository)


Service = Annotated[AlertService, Depends(service)]


@router.get("/monitoring-points/{key}/alert-rules", response_model=RulesView)
def rules(key: EntityId, actor: Actor, s: Service) -> Record:
    return s.rules(actor, key)


@router.patch("/monitoring-points/{key}/alert-rules", response_model=RulesView)
def configure(key: EntityId, body: ConfigureRules, actor: Actor, s: Service) -> Record:
    return s.configure(actor, key, body)


@router.get("/monitoring-points/{key}/alerts", response_model=Page[AlertView])
def history(
    key: EntityId,
    actor: Actor,
    s: Service,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    cursor: EntityId | None = None,
) -> Record:
    return s.history(actor, key, limit, cursor)


@router.post("/monitoring-points/{key}/alerts/evaluate", response_model=EvaluationView)
def evaluate(key: EntityId, body: Input, actor: Actor, s: Service) -> Record:
    return s.evaluate(actor, key)
