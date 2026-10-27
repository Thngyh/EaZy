"""Authenticated wallet and isolated test-verifier endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from eazy.management.api import Actor, Limit
from eazy.management.models import EntityId
from eazy.management.ports import Record
from eazy.wallets.models import AdjustmentRequest, DecisionRequest, TopupRequest, TransferRequest
from eazy.wallets.service import WalletService

router = APIRouter()


def service(request: Request) -> WalletService:
    return WalletService(request.app.state.management_repository, request.app.state.settings)


Service = Annotated[WalletService, Depends(service)]


@router.get("/wallets/personal")
def personal(p: Actor, s: Service) -> Record:
    return s.personal(p)


@router.get("/wallets/home")
def homes(p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None) -> Record:
    return s.homes(p, limit, cursor)


@router.get("/wallets/topup-requests")
def requests(p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None) -> Record:
    return s.requests(p, limit, cursor)


@router.post("/wallets/topup-requests", status_code=201)
def topup(body: TopupRequest, p: Actor, s: Service) -> Record:
    return s.topup(p, body.model_dump())


@router.post("/wallets/transfers")
def transfer(body: TransferRequest, p: Actor, s: Service) -> Record:
    return s.transfer(p, body.model_dump())


@router.get("/wallets/{key}")
def detail(key: EntityId, p: Actor, s: Service) -> Record:
    return s.detail(p, key)


@router.get("/wallets/{key}/transactions")
def history(
    key: EntityId, p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None
) -> Record:
    return s.history(p, key, limit, cursor)


@router.post("/wallets/{key}/adjustments")
def adjustment(key: EntityId, body: AdjustmentRequest, p: Actor, s: Service) -> Record:
    return s.adjustment(p, key, body.model_dump())


@router.get("/financial/receipts/{key}")
def receipt(key: EntityId, p: Actor, s: Service) -> Record:
    return s.receipt(p, key)


@router.get("/admin/topup-requests")
def admin_requests(
    p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None
) -> Record:
    return s.requests(p, limit, cursor, admin=True)


@router.post("/admin/topup-requests/{key}/approve")
def approve(key: EntityId, body: DecisionRequest, p: Actor, s: Service, request: Request) -> Record:
    return s.decide(
        p, key, True, body.model_dump(), request.app.state.authentication.identities.current_role
    )


@router.post("/admin/topup-requests/{key}/reject")
def reject(key: EntityId, body: DecisionRequest, p: Actor, s: Service, request: Request) -> Record:
    return s.decide(
        p, key, False, body.model_dump(), request.app.state.authentication.identities.current_role
    )
