"""Durable Demo supply policy backed by the real isolated Home Wallet.

No physical transport or fictional balance. Simulator acknowledgements are explicit
and always keep physically_confirmed_supply UNKNOWN. AI has no mutation entrypoint.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from eazy.config import Settings
from eazy.domain import Principal
from eazy.management.ports import ManagementRepository, Record, UnitOfWork
from eazy.management.service import ManagementService, digest, fail
from eazy.notifications.events import emit
from eazy.telemetry.sources import binding_origin, binding_source, epoch_collection
from eazy.wallets.service import WalletService


class SupplyPolicy:
    def __init__(
        self,
        repository: ManagementRepository,
        settings: Settings,
        clock: Callable[[], datetime] | None = None,
    ):
        self.repository, self.settings = repository, settings
        self.clock = clock or (lambda: datetime.now(UTC))
        self.management = ManagementService(repository, clock=self.clock)
        self.wallets = WalletService(repository, settings, self.clock)

    def guard(self) -> None:
        self.wallets.guard()
        self.settings.validate_profile()
        if self.settings.control_demo_enabled is not True:
            fail("DEMONSTRATION_DISABLED", "Simulated supply is unavailable.", 409)

    def _context(
        self, tx: UnitOfWork, actor: Principal, key: str
    ) -> tuple[Record, Record, Record | None, bool]:
        prop = self.management.property(tx, actor, key)
        point = self.management.effective_point(tx, actor, key)
        if prop["usage"] != "RENTAL" or prop["billing_mode"] != "PREPAID":
            fail("MONITORING_ONLY", "Monitoring Only has no supply controls.")
        wallet = tx.get("wallets", digest("home:" + point["id"]))
        binding = (
            tx.get("deviceBindings", point["active_binding_id"])
            if point["active_binding_id"]
            else None
        )
        fresh = False
        if binding and binding["status"] == "ACTIVE":
            source = binding_source(binding)
            accepted_source = (
                source == "LOCAL_SIMULATOR" or binding_origin(binding) == "SYNTHETIC_TEST"
            )
            epoch = tx.get(epoch_collection(binding_source(binding)), binding["energy_epoch"])
            reading = (
                tx.get("acceptedReadings", epoch["last_checkpoint_id"])
                if epoch and epoch.get("last_checkpoint_id")
                else None
            )
            fresh = bool(
                reading
                and epoch
                and not epoch.get("blocked")
                and accepted_source
                and reading.get("provenance") == source
                and reading.get("energy_epoch") == binding["energy_epoch"]
                and reading.get("monitoring_point_id") == point["id"]
                and reading["quality"] == "ACCEPTED"
                and reading["binding_id"] == binding["id"]
                and 0
                <= (self.clock() - datetime.fromisoformat(reading["measured_at"])).total_seconds()
                <= 120
            )
        return prop, point, wallet, fresh

    def view(self, actor: Principal, key: str) -> Record:
        self.guard()

        def read(tx: UnitOfWork) -> Record:
            _, _, wallet, fresh = self._context(tx, actor, key)
            state = tx.get("supplyPolicies", key) or {
                "id": key,
                "desired": "UNKNOWN",
                "owner_stop": False,
                "command": None,
                "version": 0,
                "simulated_confirmed_supply": "UNKNOWN",
            }
            safety = bool((tx.get("safetyLocks", key) or {}).get("locked", False))
            return {
                **state,
                "available_sen": wallet["available_sen"] if wallet else None,
                "online": fresh,
                "safety_lock": safety,
                "physically_confirmed_supply": "UNKNOWN",
                "simulation": True,
                "source": "HOME_WALLET_LEDGER",
                "physical_control": False,
            }

        return self.repository.run(read)

    def evaluate(
        self,
        actor: Principal,
        key: str,
        *,
        action: str | None = None,
        token: str | None = None,
        reason: str = "",
        confirmed: bool = False,
    ) -> Record:
        self.guard()
        if action:
            self.management.owner(actor)
            if (
                action not in {"STOP", "RESTORE"}
                or not token
                or not 16 <= len(token) <= 128
                or not reason.strip()
                or not confirmed
            ):
                fail("CONFIRMATION_REQUIRED", "Confirm the action with a reason.", 422)
        now = self.clock().astimezone(UTC)

        def write(tx: UnitOfWork, timestamp: str) -> Record:
            _, point, wallet, fresh = self._context(tx, actor, key)
            if wallet is None:
                fail("WALLET_NOT_READY", "Open the Home Wallet before evaluating supply.")
            safety = bool((tx.get("safetyLocks", key) or {}).get("locked", False))
            periods = tx.find("billingPeriods", {"property_id": key}, limit=51)
            if len(periods) > 50:
                fail("POLICY_REVIEW_REQUIRED", "Bill history needs bounded review.")
            overdue = any(
                row["outstanding_sen"] > 0
                and row.get("due_at")
                and now > datetime.fromisoformat(row["due_at"])
                for row in periods
            )
            state = tx.get("supplyPolicies", key) or {
                "id": key,
                "owner_stop": False,
                "version": 0,
                "desired": "UNKNOWN",
                "simulated_confirmed_supply": "UNKNOWN",
                "command": None,
                "previous_balance_sen": None,
                "armed": {"1500": True, "1000": True, "500": True},
            }
            operation = digest(f"supply:{key}:{actor.uid}:{token}") if action else None
            if operation:
                previous = tx.get("supplyActions", operation)
                signature = digest(str((action, reason, confirmed)))
                if previous:
                    if previous["payload_hash"] != signature:
                        fail("IDEMPOTENCY_CONFLICT", "Action key has different details.")
                    return state
                if action == "RESTORE" and (
                    wallet["available_sen"] <= 0 or overdue or safety or not fresh
                ):
                    fail(
                        "RESTORE_BLOCKED",
                        "Balance, overdue, safety or meter conditions block restoration.",
                    )
                state = {**state, "owner_stop": action == "STOP"}
                tx.create(
                    "supplyActions",
                    operation,
                    {
                        "id": operation,
                        "payload_hash": signature,
                        "reason": reason,
                        "actor_uid": actor.uid,
                        "created_at": timestamp,
                    },
                )
            balance = wallet["available_sen"]
            from eazy.notifications.credit import observe_credit

            crossings = observe_credit(tx, wallet, timestamp)
            if state["previous_balance_sen"] == balance:
                crossings = []
            armed = (tx.get("creditAlertStates", wallet["id"]) or {})["armed"]
            desired = (
                "OFF"
                if safety or state["owner_stop"] or overdue or balance == 0
                else "ON"
                if fresh
                else "UNKNOWN"
            )
            version = state["version"] + 1
            command = state["command"]
            if overdue and not state.get("overdue"):
                emit(
                    tx,
                    "overdue:" + key + ":" + str(wallet["version"]),
                    "OVERDUE",
                    "An unpaid electricity bill is overdue",
                    timestamp,
                    property_id=key,
                    target="bills",
                )
            changed = desired != state["desired"]
            binding_id = point["active_binding_id"]
            command_available = binding_id is not None and desired != "UNKNOWN"
            retry = bool(
                command
                and desired != "UNKNOWN"
                and (
                    command["binding_id"] != binding_id
                    or (not command_available and command["status"] == "QUEUED")
                    or (
                        command_available
                        and (
                            command["status"] in {"EXPIRED", "SUPERSEDED", "UNAVAILABLE"}
                            or (
                                command["status"] == "QUEUED"
                                and now >= datetime.fromisoformat(command["expires_at"])
                            )
                        )
                    )
                )
            )
            if changed or retry:
                command = {
                    "id": digest(f"supply-command:{key}:{version}:{desired}"),
                    "desired": desired,
                    "binding_id": binding_id,
                    "issued_at": timestamp,
                    "expires_at": (now + timedelta(seconds=30)).isoformat(),
                    "status": "QUEUED" if command_available else "UNAVAILABLE",
                }
                if changed and command_available:
                    emit(
                        tx,
                        command["id"],
                        "SUPPLY_REQUEST",
                        f"Simulated supply {desired.lower()} requested",
                        timestamp,
                        property_id=key,
                        target="supply",
                    )
            state = {
                **state,
                "desired": desired,
                "version": version,
                "command": command,
                "overdue": bool(overdue),
                "previous_balance_sen": balance,
                "armed": armed,
                "crossed_thresholds_sen": crossings,
                "updated_at": timestamp,
            }
            tx.put("supplyPolicies", key, state)
            return state

        self.wallets.run(actor, write)
        return self.view(actor, key)

    def acknowledge_simulated(self, actor: Principal, key: str) -> Record:
        """Trusted local simulator adapter; deliberately no public acknowledgement route."""
        self.guard()

        def write(tx: UnitOfWork) -> None:
            _, point, wallet, fresh = self._context(tx, actor, key)
            state = tx.get("supplyPolicies", key)
            if state is None:
                return
            command = state.get("command")
            if not command or command["status"] != "QUEUED":
                return
            if self.clock() >= datetime.fromisoformat(command["expires_at"]):
                tx.put(
                    "supplyPolicies", key, {**state, "command": {**command, "status": "EXPIRED"}}
                )
                return
            if not fresh or command["binding_id"] != point["active_binding_id"]:
                return
            safety = bool((tx.get("safetyLocks", key) or {}).get("locked", False))
            periods = tx.find("billingPeriods", {"property_id": key}, limit=51)
            overdue = len(periods) > 50 or any(
                row["outstanding_sen"] > 0
                and row.get("due_at")
                and self.clock() > datetime.fromisoformat(row["due_at"])
                for row in periods
            )
            desired = (
                "OFF"
                if safety
                or state["owner_stop"]
                or overdue
                or wallet is None
                or wallet["available_sen"] == 0
                else "ON"
            )
            if command["desired"] != desired:
                tx.put(
                    "supplyPolicies", key, {**state, "command": {**command, "status": "SUPERSEDED"}}
                )
                return
            tx.put(
                "supplyPolicies",
                key,
                {
                    **state,
                    "command": {**command, "status": "SIMULATED_CONFIRMED"},
                    "simulated_confirmed_supply": command["desired"],
                },
            )
            emit(
                tx,
                "ack:" + command["id"],
                "SUPPLY_SIMULATED",
                (
                    f"Simulated supply {command['desired'].lower()} acknowledged; "
                    "physical state unknown"
                ),
                self.clock().isoformat(),
                property_id=key,
                target="supply",
            )

        self.repository.run(write)
        return self.view(actor, key)
