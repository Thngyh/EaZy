"""Bounded per-process Local demo sessions, never financial/device persistence.

All repository callbacks are read-only current-scope checks. In-memory state is
explicitly ephemeral and serialized only within this process; not distributed.
Fixture TTL, credit and command timings are demonstration parameters, not Stage5B
policy. No wallet repository, actuator, transport or background task is imported.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from threading import RLock
from typing import cast
from uuid import uuid4

from eazy.demonstrations.control import ControlDemo
from eazy.demonstrations.models import DemoAction, StartDemo
from eazy.domain import AppError, Principal, Role
from eazy.management.ports import ManagementRepository, Record
from eazy.management.service import ManagementService

SESSION_SECONDS = 900
COMMAND_SECONDS = 30
MAX_SESSIONS = 32


@dataclass
class Session:
    id: str
    point_version: int
    scenario: str
    start_key: str
    start_signature: str
    binding: str
    model: ControlDemo
    created: float
    touched: float
    offset: int = 0
    actions: dict[str, tuple[str, str]] = field(default_factory=dict)


class ControlDemonstrations:
    def __init__(
        self, repository: ManagementRepository, clock: Callable[[], float] = time.monotonic
    ):
        self.repository, self.clock = repository, clock
        self.management = ManagementService(repository)
        self.lock = RLock()
        self.sessions: dict[str, Session] = {}

    def point(self, actor: Principal, key: str) -> Record:
        return self.repository.run(
            lambda tx: self.management.authorized(tx, actor, "monitoring_point", key)
        )

    def scope(self, actor: Principal, key: str, version: int) -> None:
        point = self.point(actor, key)
        if point["version"] != version:
            raise AppError(
                "DEMO_CONFIGURATION_CHANGED", "Point changed. Start a fresh demonstration.", 409
            )

    def current(self, actor: Principal, key: str) -> Session:
        point = self.point(actor, key)
        entry = self.sessions.get(key)
        if entry is None or self.clock() - entry.touched >= SESSION_SECONDS:
            if entry is not None:
                del self.sessions[key]
            raise AppError(
                "DEMO_NOT_STARTED",
                "No active local demonstration. Ask the Owner to start one.",
                404,
            )
        if point["version"] != entry.point_version:
            raise AppError(
                "DEMO_CONFIGURATION_CHANGED", "Point changed. Start a fresh demonstration.", 409
            )
        return entry

    def view(self, actor: Principal, key: str) -> Record:
        with self.lock:
            try:
                entry = self.current(actor, key)
            except AppError as error:
                if error.code != "DEMO_NOT_STARTED":
                    raise
                return {
                    "available": False,
                    "monitoring_point_id": key,
                    "mode": "SYNTHETIC_NON_POSTING",
                    "reason": "NOT_STARTED_OR_EXPIRED",
                }
            return self.snapshot(actor, key, entry)

    def snapshot(
        self, actor: Principal, key: str, entry: Session, outcome: str | None = None
    ) -> Record:
        value = entry.model.view(actor)  # Recheck actual resource scope, no cache of permissions.
        entry.touched = self.clock()
        return {
            **value,
            "available": True,
            "monitoring_point_id": key,
            "session_id": entry.id,
            "scenario": entry.scenario,
            "scenario_label": "SYNTHETIC NON-POSTING DEMONSTRATION",
            "persistence": "EPHEMERAL_SINGLE_PROCESS",
            "command_ttl_seconds": COMMAND_SECONDS,
            "demo_clock_offset_seconds": entry.offset,
            "outcome": outcome,
        }

    def start(self, actor: Principal, key: str, body: StartDemo) -> Record:
        self.management.owner(actor)
        with self.lock:
            point = self.point(actor, key)
            now = self.clock()
            for old_key, entry in tuple(self.sessions.items()):
                if now - entry.touched >= SESSION_SECONDS:
                    del self.sessions[old_key]
            previous = self.sessions.get(key)
            signature = body.model_dump_json(exclude={"operation_key"})
            if previous and previous.start_key == body.operation_key:
                if previous.start_signature != signature:
                    raise AppError(
                        "IDEMPOTENCY_CONFLICT", "Start key has a different scenario.", 409
                    )
                return self.snapshot(actor, key, previous)
            if body.expected_session_id != (previous.id if previous else None):
                raise AppError(
                    "DEMO_SESSION_CHANGED", "Refresh the demonstration before restarting.", 409
                )
            if previous is None and len(self.sessions) >= MAX_SESSIONS:
                raise AppError("DEMO_CAPACITY", "Local demonstration capacity reached.", 429, True)
            identifier = uuid4().hex
            binding = "synthetic-demo-" + identifier
            model = ControlDemo(
                session=identifier,
                binding=binding,
                owner_uid=point["owner_uid"],
                authorize=lambda p: self.scope(p, key, point["version"]),
                prepaid_enabled=point["prepaid_enabled"],
                fixture_credit_sen=10_000,
                command_ttl_seconds=COMMAND_SECONDS,
                max_attempts=3,
            )
            zero = body.scenario in {"ZERO_UNRESOLVED", "ZERO_FIXTURE_EVALUATED"}
            model.fixture_inputs(
                credit_sen=0 if zero else 10_000,
                transfer_evaluated=body.scenario == "ZERO_FIXTURE_EVALUATED",
                safety_locked=body.scenario == "SAFETY_LOCKED",
                online=False,
            )
            entry = Session(
                identifier,
                point["version"],
                body.scenario,
                body.operation_key,
                signature,
                binding,
                model,
                now,
                now,
            )
            self.sessions[key] = entry
            return self.snapshot(actor, key, entry, "DEMO_STARTED")

    def act(self, actor: Principal, key: str, body: DemoAction) -> Record:
        with self.lock:
            try:
                entry = self.current(actor, key)
            except AppError as error:
                if error.code != "DEMO_NOT_STARTED":
                    raise
                raise AppError(
                    "DEMO_SESSION_CHANGED", "Refresh the current demonstration.", 409
                ) from None
            if entry.id != body.session_id:
                raise AppError("DEMO_SESSION_CHANGED", "Refresh the current demonstration.", 409)
            if body.action == "TENANT_TOP_UP":
                if actor.role != Role.TENANT:
                    raise AppError(
                        "TENANT_REQUIRED", "Only a scoped Tenant can simulate a top-up.", 403
                    )
            else:
                self.management.owner(actor)
            signature = actor.uid + ":" + body.model_dump_json(exclude={"operation_key"})
            if body.operation_key in entry.actions:
                prior, outcome = entry.actions[body.operation_key]
                if prior != signature:
                    raise AppError("IDEMPOTENCY_CONFLICT", "Demo key has a different action.", 409)
                return self.snapshot(actor, key, entry, outcome)
            if len(entry.actions) >= 128:
                raise AppError("DEMO_LIMIT", "Start a fresh bounded demonstration.", 409)
            now = int(self.clock() - entry.created) + entry.offset
            value = cast(Record, entry.model.view(actor))
            if body.action == "OWNER_STOP":
                outcome = entry.model.owner_stop(
                    actor, key=body.operation_key, confirmed=body.confirmed
                )
            elif body.action == "OWNER_RESTORE":
                outcome = entry.model.owner_restore(actor, key=body.operation_key)
            elif body.action == "TENANT_TOP_UP":
                assert body.amount_sen is not None
                outcome = entry.model.tenant_top_up(
                    actor, key=body.operation_key, amount_sen=body.amount_sen
                )
            elif body.action in {"SIMULATE_CONNECT", "SIMULATE_DISCONNECT"}:
                entry.model.fixture_inputs(
                    credit_sen=value["fixture_available_sen"],
                    transfer_evaluated=value["eligible_transfer_evaluation"] == "FIXTURE_EVALUATED",
                    safety_locked=value["safety_lock"],
                    online=body.action == "SIMULATE_CONNECT",
                )
                outcome = body.action
            elif body.action == "QUEUE_COMMAND":
                command = entry.model.dispatch(actor, key="dispatch:" + body.operation_key, now=now)
                outcome = "SIMULATED_COMMAND_QUEUED" if command else "DEMO_POLICY_UNRESOLVED"
            else:
                pending = [
                    c
                    for c in value["commands"]
                    if c["revision"] == value["revision"] and c["status"] in {"QUEUED", "SENT"}
                ]
                if not pending:
                    raise AppError(
                        "DEMO_NO_PENDING_COMMAND", "Queue a current simulated command first.", 409
                    )
                command_row = pending[-1]
                if body.action == "DELIVER_COMMAND":
                    result = entry.model.send_attempt(command_row["id"], now=now)
                    outcome = (
                        "SIMULATED_RECEIPT_ONLY"
                        if result.status == "SENT"
                        else "SIMULATED_" + result.status
                    )
                elif body.action == "EXPIRE_COMMAND":
                    entry.offset += COMMAND_SECONDS + 1
                    result = entry.model.send_attempt(
                        command_row["id"], now=now + COMMAND_SECONDS + 1
                    )
                    outcome = "SIMULATED_" + result.status
                else:
                    if command_row["status"] != "SENT":
                        raise AppError(
                            "DEMO_RECEIPT_REQUIRED", "Simulate delivery before observation.", 409
                        )
                    confirmed = entry.model.simulated_ack(
                        command_row["id"],
                        binding=entry.binding,
                        observed=command_row["desired"],
                        now=now,
                    )
                    outcome = "SIMULATED_CONFIRMED" if confirmed else "SIMULATED_OBSERVATION_ONLY"
            entry.actions[body.operation_key] = (signature, outcome)
            return self.snapshot(actor, key, entry, outcome)
