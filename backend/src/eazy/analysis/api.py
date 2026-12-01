"""Authenticated Local opt-in analysis; no cloud execution or public schema change."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from eazy.analysis.service import AnalysisService
from eazy.api import current_principal
from eazy.domain import AppError, Principal
from eazy.management.models import EntityId, Input
from eazy.management.ports import Record

router = APIRouter(include_in_schema=False)
Actor = Annotated[Principal, Depends(current_principal)]


def enabled(request: Request) -> bool:
    config = request.app.state.settings
    if (
        config.analysis_enabled is not True
        or config.environment not in {"development", "test"}
        or not config.use_emulators
        or config.project_id != "demo-eazy-local"
    ):
        return False
    try:
        config.validate_profile()
    except ValueError:
        return False
    return True


@router.get("/analysis/capabilities")
def capabilities(request: Request, _actor: Actor) -> Record:
    return {
        "enabled": enabled(request),
        "advisory_only": True,
        "financial_authority": False,
        "physical_control": False,
        "external_delivery": False,
    }


def service(request: Request) -> AnalysisService:
    if not enabled(request):
        raise AppError("ANALYSIS_DISABLED", "Local analysis is unavailable.", 409)
    return AnalysisService(request.app.state.management_repository)


Service = Annotated[AnalysisService, Depends(service)]


@router.get("/monitoring-points/{key}/analysis")
def current(key: EntityId, actor: Actor, analysis: Service) -> Record:
    return analysis.analyze(actor, key)


@router.get("/monitoring-points/{key}/analysis/access")
def access(key: EntityId, actor: Actor, analysis: Service) -> Record:
    return analysis.access(actor, key)


@router.post("/monitoring-points/{key}/analysis/evaluate")
def evaluate(key: EntityId, body: Input, actor: Actor, analysis: Service) -> Record:
    return analysis.analyze(actor, key, persist=True)


@router.get("/monitoring-points/{key}/analysis/history")
def history(
    key: EntityId,
    actor: Actor,
    analysis: Service,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
    cursor: EntityId | None = None,
) -> Record:
    return analysis.history(actor, key, limit, cursor)
