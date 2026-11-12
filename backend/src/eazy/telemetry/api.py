"""Scoped monitoring reads for Firebase user principals."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from eazy.api import current_principal
from eazy.domain import Principal
from eazy.management.models import EntityId
from eazy.management.ports import Record
from eazy.telemetry.models import Interval, LiveView, UsageView
from eazy.telemetry.service import TelemetryService
from eazy.telemetry.sources import Source

router = APIRouter()
Actor = Annotated[Principal, Depends(current_principal)]


def service(request: Request) -> TelemetryService:
    return TelemetryService(
        request.app.state.management_repository, request.app.state.telemetry_projection
    )


Service = Annotated[TelemetryService, Depends(service)]


@router.get("/monitoring-points/{key}/live", response_model=LiveView)
def live(key: EntityId, actor: Actor, s: Service) -> Record:
    return s.live(actor, key)


@router.get("/monitoring-points/{key}/usage", response_model=UsageView)
def usage(
    key: EntityId,
    actor: Actor,
    s: Service,
    interval: Interval = "day",
    start: datetime | None = None,
    end: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 50,
    cursor: datetime | None = None,
    source: Source | None = None,
) -> Record:
    return s.usage(actor, key, interval, start, end, limit, cursor, source)
