"""Owner pricing configuration and authenticated, non-posting point previews."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from eazy.api import current_principal
from eazy.domain import Principal
from eazy.management.models import EntityId, Input
from eazy.management.ports import Record
from eazy.pricing.billing import DemoBilling
from eazy.pricing.models import (
    BillPaymentRequest,
    Month,
    PreviewView,
    PricingChange,
    PricingView,
    RateEvidence,
)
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


def billing(request: Request) -> DemoBilling:
    return DemoBilling(request.app.state.management_repository, request.app.state.settings)


Billing = Annotated[DemoBilling, Depends(billing)]


@router.get("/properties/{key}/bills")
def bills(
    key: EntityId,
    actor: Actor,
    s: Billing,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    cursor: EntityId | None = None,
) -> Record:
    return s.bills(actor, key, limit, cursor)


@router.get("/properties/{key}/bills/{identifier}")
def bill_detail(key: EntityId, identifier: EntityId, actor: Actor, s: Billing) -> Record:
    return s.bill(actor, key, identifier)


@router.post("/properties/{key}/bills/pay")
def pay_bills(key: EntityId, body: BillPaymentRequest, actor: Actor, s: Billing) -> Record:
    return s.pay(actor, key, body.model_dump())


@router.post("/properties/{key}/billing/evaluate")
def evaluate_bill(key: EntityId, body: Input, actor: Actor, s: Billing) -> Record:
    return s.evaluate(actor, key)


@router.post("/properties/{key}/billing/{period}/close")
def close_bill(key: EntityId, period: Month, body: Input, actor: Actor, s: Billing) -> Record:
    return s.evaluate(actor, key, period, close=True)
