from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from eazy.api import current_principal
from eazy.domain import Principal
from eazy.management.models import (
    ApproveJoin,
    ArchivedPropertyView,
    AssignDevice,
    BindingView,
    DeviceEdit,
    DeviceView,
    EndTenancy,
    EntityId,
    Input,
    InviteCreate,
    InviteCreated,
    InviteView,
    JoinCreate,
    JoinView,
    Page,
    PointCreate,
    PointEdit,
    PointView,
    PropertyDeletionStatus,
    PropertyEdit,
    PropertyRegistration,
    PropertyView,
    TenancyView,
    UnitCreate,
    UnitEdit,
    UnitView,
    VersionInput,
)
from eazy.management.ports import Record, UnitOfWork
from eazy.management.service import ManagementService, digest
from eazy.wallets.service import WalletService

router = APIRouter()
Actor = Annotated[Principal, Depends(current_principal)]
Limit = Annotated[int, Query(ge=1, le=50)]


def service(request: Request) -> ManagementService:
    return ManagementService(request.app.state.management_repository, request.state.request_id)


Service = Annotated[ManagementService, Depends(service)]


@router.get("/properties", response_model=Page[PropertyView])
def properties(p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None) -> Record:
    return s.list_properties(p, limit, cursor)


@router.post("/properties", response_model=PropertyView, status_code=201)
def create_property(body: PropertyRegistration, p: Actor, s: Service) -> Record:
    return s.create_property(p, body.model_dump())


@router.get("/properties/archived", response_model=Page[ArchivedPropertyView])
def archived_properties(
    p: Actor, s: Service, request: Request, limit: Limit = 20, cursor: EntityId | None = None
) -> Record:
    settings = request.app.state.settings
    if settings.financial_simulation:
        WalletService(s.repository, settings).guard()
    return s.list_archived_properties(
        p, limit, cursor, include_financial=settings.financial_simulation
    )


@router.get("/properties/{key}/point", response_model=PointView)
def property_point(key: EntityId, p: Actor, s: Service) -> Record:
    return s.run(p, None, lambda tx, now, op: s.effective_point(tx, p, key))


@router.get("/properties/{key}", response_model=PropertyView)
def property_detail(key: EntityId, p: Actor, s: Service) -> Record:
    return s.read(p, "property", key)


@router.get("/properties/{key}/deletion-status", response_model=PropertyDeletionStatus)
def property_deletion_status(key: EntityId, p: Actor, s: Service) -> Record:
    return s.property_deletion_status(p, key)


@router.patch("/properties/{key}", response_model=PropertyView)
def edit_property(key: EntityId, body: PropertyEdit, p: Actor, s: Service) -> Record:
    return s.edit(
        p,
        "property",
        key,
        body.model_dump(exclude={"expected_version"}, exclude_unset=True),
        body.expected_version,
    )


@router.get("/properties/{key}/units", response_model=Page[UnitView])
def units(
    key: EntityId, p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None
) -> Record:
    return s.list_children(p, key, "unit", limit, cursor)


@router.post("/properties/{key}/units", response_model=UnitView, status_code=201)
def create_unit(key: EntityId, body: UnitCreate, p: Actor, s: Service) -> Record:
    return s.reject_legacy_creation(p, key)


@router.get("/units/{key}", response_model=UnitView)
def unit_detail(key: EntityId, p: Actor, s: Service) -> Record:
    return s.read(p, "unit", key)


@router.patch("/units/{key}", response_model=UnitView)
def edit_unit(key: EntityId, body: UnitEdit, p: Actor, s: Service) -> Record:
    return s.edit(
        p,
        "unit",
        key,
        body.model_dump(exclude={"expected_version"}, exclude_unset=True),
        body.expected_version,
    )


@router.get("/properties/{key}/monitoring-points", response_model=Page[PointView])
def points(
    key: EntityId, p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None
) -> Record:
    return s.list_children(p, key, "monitoring_point", limit, cursor)


@router.post("/properties/{key}/monitoring-points", response_model=PointView, status_code=201)
def create_point(key: EntityId, body: PointCreate, p: Actor, s: Service) -> Record:
    return s.reject_legacy_creation(p, key)


@router.get("/monitoring-points/{key}", response_model=PointView)
def point_detail(key: EntityId, p: Actor, s: Service) -> Record:
    return s.read(p, "monitoring_point", key)


@router.patch("/monitoring-points/{key}", response_model=PointView)
def edit_point(key: EntityId, body: PointEdit, p: Actor, s: Service) -> Record:
    return s.edit(
        p,
        "monitoring_point",
        key,
        body.model_dump(exclude={"expected_version"}, exclude_unset=True),
        body.expected_version,
    )


@router.post("/properties/{key}/join-codes", response_model=InviteCreated, status_code=201)
def create_invitation(key: EntityId, body: InviteCreate, p: Actor, s: Service) -> Record:
    return s.create_invite(p, key, body.valid_hours)


@router.get("/properties/{key}/join-codes", response_model=Page[InviteView])
def invitations(
    key: EntityId, p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None
) -> Record:
    return s.list_owner_records(p, key, "joinCodes", limit, cursor)


@router.post("/properties/{key}/join-codes/{code_id}/revoke", response_model=InviteView)
def revoke_invitation(
    key: EntityId, code_id: EntityId, body: VersionInput, p: Actor, s: Service
) -> Record:
    return s.revoke_invite(p, key, code_id, body.expected_version)


@router.post("/join-requests", response_model=JoinView)
def request_join(body: JoinCreate, p: Actor, s: Service) -> Record:
    return s.submit_join(p, body.code.get_secret_value())


@router.get("/join-requests", response_model=Page[JoinView])
def my_requests(p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None) -> Record:
    return s.list_my(p, "joinRequests", limit, cursor)


@router.get("/join-requests/{key}", response_model=JoinView)
def join_detail(key: EntityId, p: Actor, s: Service) -> Record:
    return s.read(p, "join_request", key)


@router.get("/properties/{key}/join-requests", response_model=Page[JoinView])
def pending_requests(
    key: EntityId, p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None
) -> Record:
    return s.list_owner_records(p, key, "joinRequests", limit, cursor)


@router.post("/join-requests/{key}/approve", response_model=TenancyView)
def approve_join(key: EntityId, body: ApproveJoin, p: Actor, s: Service) -> Record:
    return s.decide_join(p, key, True, body.unit_ids, body.monitoring_point_ids)


@router.post("/join-requests/{key}/reject", response_model=JoinView)
def reject_join(key: EntityId, body: Input, p: Actor, s: Service) -> Record:
    return s.decide_join(p, key, False, [], [])


@router.get("/properties/{key}/tenancies", response_model=Page[TenancyView])
def tenancies(
    key: EntityId, p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None
) -> Record:
    return s.list_owner_records(p, key, "tenancies", limit, cursor)


@router.get("/tenancies", response_model=Page[TenancyView])
def my_tenancies(p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None) -> Record:
    return s.list_my(p, "tenancies", limit, cursor)


@router.get("/tenancies/{key}", response_model=TenancyView)
def tenancy_detail(key: EntityId, p: Actor, s: Service) -> Record:
    return s.read(p, "tenancy", key)


@router.post("/tenancies/{key}/end", response_model=TenancyView)
def end_tenancy(key: EntityId, body: EndTenancy, p: Actor, s: Service) -> Record:
    return s.end_tenancy(p, key, body.expected_version, body.reason)


@router.get("/devices", response_model=Page[DeviceView])
def devices(p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None) -> Record:
    return s.list_devices(p, limit, cursor)


@router.get("/devices/{key}", response_model=DeviceView)
def device_detail(key: EntityId, p: Actor, s: Service) -> Record:
    return s.read(p, "device", key)


@router.patch("/devices/{key}", response_model=DeviceView)
def edit_device(key: EntityId, body: DeviceEdit, p: Actor, s: Service) -> Record:
    return s.edit(p, "device", key, {"name": body.name}, body.expected_version)


@router.post("/monitoring-points/{key}/device-bindings", response_model=PointView)
def bind_device(key: EntityId, body: AssignDevice, p: Actor, s: Service) -> Record:
    return s.bind_device(p, key, body.device_id, body.expected_version)


@router.post("/monitoring-points/{key}/device-bindings/end", response_model=PointView)
def unbind_device(key: EntityId, body: VersionInput, p: Actor, s: Service) -> Record:
    return s.bind_device(p, key, None, body.expected_version)


@router.get("/monitoring-points/{key}/device-bindings", response_model=Page[BindingView])
def device_history(
    key: EntityId, p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None
) -> Record:
    return s.list_bindings(p, key, limit, cursor)


@router.get("/units/{key}/tenancies", response_model=Page[TenancyView])
def unit_tenancies(
    key: EntityId, p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None
) -> Record:
    return s.list_unit_tenancies(p, key, limit, cursor)


@router.post("/properties/{key}/remove", response_model=PropertyView)
def remove_property(key: EntityId, body: VersionInput, p: Actor, s: Service) -> Record:
    return s.remove_property(p, key, body.expected_version)


@router.get("/properties/{key}/tenant-summary")
def tenant_summary(
    key: EntityId, p: Actor, s: Service, limit: Limit = 20, cursor: EntityId | None = None
) -> Record:
    s.owner(p)

    def read(tx: UnitOfWork) -> Record:
        s.property(tx, p, key)
        page = s.page(
            tx.find("tenancies", {"property_id": key}, limit=limit + 1, after=cursor), limit
        )
        page["items"] = [
            {
                **row,
                "username": (tx.get("accountProfiles", digest(row["tenant_uid"])) or {}).get(
                    "username"
                ),
                "avatar": (tx.get("accountProfiles", digest(row["tenant_uid"])) or {}).get("avatar")
                if row.get("status") == "ACTIVE"
                else None,
            }
            for row in page["items"]
        ]
        return page

    return s.repository.run(read)
