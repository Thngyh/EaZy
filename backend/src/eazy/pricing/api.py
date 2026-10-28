"""Owner pricing configuration and authenticated, non-posting point previews."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from eazy.api import current_principal
from eazy.domain import Principal
from eazy.management.models import EntityId
from eazy.management.ports import Record
from eazy.pricing.models import Month, PreviewView, PricingChange, PricingView, RateEvidence
from eazy.pricing.service import PricingService

router = APIRouter()
Actor = Annotated[Principal, Depends(current_principal)]


def service(request: Request) -> PricingService:
    return PricingService(request.app.state.management_repository)


Service = Annotated[PricingService, Depends(service)]


@router.get("/monitoring-points/{key}/pricing", response_model=PricingView)
def get_pricing(key: EntityId, actor: Actor, s: Service) -> Record:
    return s.detail(actor, key)


@router.patch("/monitoring-points/{key}/pricing", response_model=RateEvidence)
def set_pricing(key: EntityId, body: PricingChange, actor: Actor, s: Service) -> Record:
    return s.configure(actor, key, body.model_dump())


@router.get("/monitoring-points/{key}/billing/preview", response_model=PreviewView)
def billing_preview(
    key: EntityId,
    actor: Actor,
    s: Service,
    period: Annotated[Month | None, Query()] = None,
) -> Record:
    return s.preview(actor, key, period)
