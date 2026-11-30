"""Isolated synthetic control model; NOT a billing or physical-control adapter.

No Firebase, networking, wallet repository, device transport, timer or persistence.
The caller supplies current scope verification for every user operation. Any
future API/UI adapter must keep the Local-only synthetic boundary explicit.
Fixture credit and transfer-evaluation inputs do not implement Stage5B policy.
Expiry/attempt limits are explicit scenario parameters, not production defaults.
"""

from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from typing import Literal

from eazy.domain import AppError, Principal, Role

Supply = Literal["ON", "OFF", "UNKNOWN"]
Transfer = Literal["UNRESOLVED", "FIXTURE_EVALUATED"]
CommandState = Literal["QUEUED", "SENT", "SIMULATED_CONFIRMED", "FAILED", "EXPIRED", "SUPERSEDED"]


@dataclass(frozen=True)
class Command:
    id: str
    binding: str
    revision: int
    desired: Supply
    issued_at: int
    expires_at: int
    status: CommandState = "QUEUED"
    attempts: int = 0


class ControlDemo:
    """Single-threaded scenario model. It has no real financial or device effects.

    A future concurrent server adapter needs its own serialization/idempotent
    storage. This in-memory model makes no distributed or durable claim.
    """

    def __init__(
        self,
        *,
        session: str,
        binding: str,
        owner_uid: str,
        authorize: Callable[[Principal], None],
        prepaid_enabled: bool,
        fixture_credit_sen: int,
        command_ttl_seconds: int,
        max_attempts: int,
    ) -> None:
        self._integer(fixture_credit_sen, 0, 100_000_000)
        self._integer(command_ttl_seconds, 1, 3600)
        self._integer(max_attempts, 1, 10)
        if not session or not binding or not owner_uid or type(prepaid_enabled) is not bool:
            raise ValueError("Explicit synthetic scenario configuration required")
        self._session, self._binding, self._owner_uid = session, binding, owner_uid
        self._authorize = authorize
        self._prepaid = prepaid_enabled
        self._credit = fixture_credit_sen
        self._ttl, self._attempts = command_ttl_seconds, max_attempts
        self._owner_stop = self._safety = self._online = False
        self._transfer: Transfer = "UNRESOLVED"
        self._simulated_actual: Supply = "UNKNOWN"
        self._revision = 1
        self._clock = 0
        self._commands: dict[str, Command] = {}
        self._operations: dict[str, tuple[tuple[object, ...], object]] = {}
        self._history: list[dict[str, object]] = []
        self._observations: dict[tuple[str, Supply], bool] = {}

    @staticmethod
    def _integer(value: int, minimum: int, maximum: int) -> None:
        if type(value) is not int or not minimum <= value <= maximum:
            raise ValueError("Bounded integer scenario value required")

    def _time(self, now: int) -> None:
        self._integer(now, self._clock, 2**53 - 1)
        self._clock = now

    def _scope(self, actor: Principal, *, owner: bool = False, tenant: bool = False) -> None:
        if actor.role not in {Role.OWNER, Role.TENANT}:
            raise AppError("DEMO_ROLE_REQUIRED", "Owner or Tenant account required.", 403)
        self._authorize(actor)
        if owner and (actor.role != Role.OWNER or actor.uid != self._owner_uid):
            raise AppError("OWNER_REQUIRED", "Only the scoped Owner can change demo locks.", 403)
        if tenant and actor.role != Role.TENANT:
            raise AppError("TENANT_REQUIRED", "Only a scoped Tenant can simulate a top-up.", 403)

    def _record(self, kind: str, **fields: object) -> None:
        if len(self._history) >= 256:
            raise AppError("DEMO_LIMIT", "Start a fresh bounded demonstration session.", 409)
        self._history.append(
            {"kind": kind, "revision": self._revision, "synthetic": True, **fields}
        )

    def _capacity(self) -> None:
        if len(self._operations) >= 128 or len(self._history) >= 250:
            raise AppError("DEMO_LIMIT", "Start a fresh bounded demonstration session.", 409)

    @property
    def _desired(self) -> Supply:
        if self._owner_stop or self._safety:
            return "OFF"
        if self._prepaid and self._credit == 0:
            return "OFF" if self._transfer == "FIXTURE_EVALUATED" else "UNKNOWN"
        return "ON"

    def _changed(self) -> None:
        self._revision += 1
        for key, command in tuple(self._commands.items()):
            if command.status in {"QUEUED", "SENT"}:
                self._commands[key] = replace(command, status="SUPERSEDED")

    def _operation(self, key: str, signature: tuple[object, ...]) -> object | None:
        if not key or len(key) > 128:
            raise ValueError("Explicit bounded operation key required")
        if key in self._operations:
            previous, result = self._operations[key]
            if previous != signature:
                raise AppError(
                    "IDEMPOTENCY_CONFLICT",
                    "Operation key has a different payload.",
                    409,
                )
            return result
        self._capacity()
        return None

    def view(self, actor: Principal) -> dict[str, object]:
        self._scope(actor)
        return {
            "synthetic": True,
            "non_posting": True,
            "financial_implementation": "NOT_STAGE5B",
            "fixture_available_sen": self._credit,
            "reference_cycle": "UNAPPROVED_NOT_INFERRED",
            "credit_percent": None,
            "prepaid_enabled": self._prepaid,
            "owner_stop": self._owner_stop,
            "safety_lock": self._safety,
            "eligible_transfer_evaluation": self._transfer,
            "desired": self._desired,
            "online": self._online,
            "simulated_confirmed_supply": self._simulated_actual,
            "physically_confirmed_supply": "UNKNOWN",
            "revision": self._revision,
            "commands": [asdict(c) for c in self._commands.values()],
            "history": [dict(row) for row in self._history],
        }

    def owner_stop(self, actor: Principal, *, key: str, confirmed: bool) -> str:
        self._scope(actor, owner=True)
        if confirmed is not True:
            raise AppError("CONFIRMATION_REQUIRED", "Confirm the simulated Owner Stop.", 422)
        signature = ("STOP", actor.uid, confirmed)
        if result := self._operation(key, signature):
            return str(result)
        self._owner_stop = True
        self._changed()
        self._record("SIMULATED_OWNER_STOP")
        self._operations[key] = (signature, "SIMULATED_STOP_REQUESTED")
        return "SIMULATED_STOP_REQUESTED"

    def owner_restore(self, actor: Principal, *, key: str) -> str:
        self._scope(actor, owner=True)
        signature = ("RESTORE", actor.uid)
        if result := self._operation(key, signature):
            return str(result)
        if self._safety or (self._prepaid and self._credit == 0):
            # Conservative DEMO behavior: blocked restore preserves Owner Stop.
            # The production response/lock-clearing policy remains unapproved.
            outcome = "SIMULATED_RESTORE_BLOCKED"
        else:
            self._owner_stop = False
            self._changed()
            outcome = "SIMULATED_RESTORE_REQUESTED"
        self._record(outcome)
        self._operations[key] = (signature, outcome)
        return outcome

    def tenant_top_up(self, actor: Principal, *, key: str, amount_sen: int) -> str:
        self._scope(actor, tenant=True)
        if not self._prepaid:
            raise AppError(
                "DEMO_PREPAID_DISABLED",
                "Monitoring-only points cannot receive demo credit.",
                409,
            )
        self._integer(amount_sen, 1, 100_000)
        signature = ("SYNTHETIC_TOP_UP", actor.uid, amount_sen)
        if result := self._operation(key, signature):
            return str(result)
        if self._credit + amount_sen > 100_000_000:
            raise ValueError("Synthetic credit limit exceeded")
        self._credit += amount_sen
        self._transfer = "UNRESOLVED"
        self._changed()
        self._record("SIMULATED_TOP_UP", amount_sen=amount_sen)
        self._operations[key] = (signature, "SIMULATED_TOP_UP_RECORDED")
        return "SIMULATED_TOP_UP_RECORDED"

    def fixture_inputs(
        self,
        *,
        credit_sen: int,
        transfer_evaluated: bool,
        safety_locked: bool,
        online: bool,
    ) -> None:
        """Scenario operator only; NEVER expose as an ordinary application endpoint.

        Explicit fixture values model outcomes, not a deduction, safety-release
        capability, Auto Transfer implementation or an approved credit denominator.
        """
        self._integer(credit_sen, 0, 100_000_000)
        if any(type(v) is not bool for v in (transfer_evaluated, safety_locked, online)):
            raise ValueError("Explicit fixture states required")
        self._capacity()
        transfer: Transfer = "FIXTURE_EVALUATED" if transfer_evaluated else "UNRESOLVED"
        changed = (self._credit, self._safety, self._transfer) != (
            credit_sen,
            safety_locked,
            transfer,
        )
        self._credit, self._safety, self._online, self._transfer = (
            credit_sen,
            safety_locked,
            online,
            transfer,
        )
        if changed:
            self._changed()
        self._record("SYNTHETIC_SCENARIO_INPUT")

    def dispatch(self, actor: Principal, *, key: str, now: int) -> Command | None:
        self._scope(actor, owner=True)
        self._time(now)
        signature = ("DISPATCH", actor.uid)
        previous = self._operation(key, signature)
        if previous is not None:
            return previous if isinstance(previous, Command) else None
        if self._desired == "UNKNOWN":
            self._operations[key] = (signature, "POLICY_UNRESOLVED")
            return None  # Unresolved eligible transfer evaluation cannot become cutoff.
        for command in self._commands.values():
            if command.revision == self._revision and command.status in {
                "QUEUED",
                "SENT",
            }:
                if command.expires_at <= now:
                    self._commands[command.id] = replace(command, status="EXPIRED")
                else:
                    self._operations[key] = (signature, command)
                    return command
        command_id = sha256(
            f"{self._session}:{self._binding}:{self._revision}:{key}".encode()
        ).hexdigest()
        command = Command(
            command_id,
            self._binding,
            self._revision,
            self._desired,
            now,
            now + self._ttl,
        )
        self._commands[command.id] = command
        self._operations[key] = (signature, command)
        self._record("SIMULATED_COMMAND_QUEUED", command_id=command.id)
        return command

    def send_attempt(self, command_id: str, *, now: int) -> Command:
        """Local test adapter only; no network request or physical device output."""
        self._time(now)
        command = self._commands[command_id]
        if command.status not in {"QUEUED", "SENT"}:
            return command
        if command.expires_at <= now:
            command = replace(command, status="EXPIRED")
        elif command.revision != self._revision or command.binding != self._binding:
            command = replace(command, status="SUPERSEDED")
        elif not self._online:
            return command
        elif command.attempts >= self._attempts:
            command = replace(command, status="FAILED")
        else:
            command = replace(command, status="SENT", attempts=command.attempts + 1)
        self._commands[command.id] = command
        return command

    def simulated_ack(self, command_id: str, *, binding: str, observed: Supply, now: int) -> bool:
        """Explicit synthetic observation. It never establishes physical supply."""
        self._time(now)
        if observed not in {"ON", "OFF"}:
            raise ValueError("An explicit simulated observation is required")
        command = self._commands[command_id]
        if binding != self._binding or command.binding != binding:
            raise AppError(
                "DEMO_BINDING_CHANGED",
                "Observation belongs to a different binding.",
                409,
            )
        observation_key = (command_id, observed)
        if observation_key in self._observations:
            return self._observations[observation_key]
        self._capacity()
        self._simulated_actual = observed  # Retain delayed evidence honestly.
        confirmed = (
            command.status == "SENT"
            and command.revision == self._revision
            and command.expires_at > now
            and command.desired == observed
            and self._desired == observed
        )
        if confirmed:
            self._commands[command.id] = replace(command, status="SIMULATED_CONFIRMED")
        self._record("SIMULATED_OBSERVATION", observed=observed, confirms_current=confirmed)
        self._observations[observation_key] = confirmed
        return confirmed
