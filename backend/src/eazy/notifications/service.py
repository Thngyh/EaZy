"""Current-scope per-recipient inbox, committed before mock delivery.

Source alerts/analysis remain immutable. Refresh is an explicit bounded pull, not
a scheduler guarantee. No real FCM, tokens, network, payments or physical command.
Real external delivery/consent and indexes are separate deployment validation.
"""

import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Protocol
from uuid import uuid4

from eazy.domain import AppError, Principal
from eazy.management.ports import ManagementRepository, Record, UnitOfWork
from eazy.management.service import ManagementService, digest
from eazy.telemetry.sources import binding_origin, binding_source, epoch_collection
from eazy.telemetry.validation import FRESH_SECONDS

ALERTS = {
    "HIGH_POWER": ("RULE_BASED_ALERT", "High observed power"),
    "POWER_INCREASE": ("RULE_BASED_ALERT", "Observed power increase"),
    "SUSTAINED_HIGH": ("RULE_BASED_ALERT", "Sustained observed power"),
    "STALE_REPORTING": ("DEVICE_OR_DATA_QUALITY_FAULT", "Reporting is missing or stale"),
}
DEMO = {
    "SIMULATED_TOP_UP": "Fictional top-up recorded",
    "SIMULATED_OWNER_STOP": "Owner Stop simulated",
    "SIMULATED_RESTORE_REQUESTED": "Restoration requested in demonstration",
    "SIMULATED_RESTORE_BLOCKED": "Demonstration restoration blocked",
}


class Delivery(Protocol):
    def send(self, message_id: str) -> str: ...


class MockDelivery:
    """No side effect; deterministic receipt is NOT evidence of actual FCM delivery."""

    def send(self, message_id: str) -> str:
        return digest("MOCK_NO_EXTERNAL_DELIVERY:" + message_id)


class Notifications:
    def __init__(
        self,
        repository: ManagementRepository,
        *,
        clock: Callable[[], datetime] | None = None,
        delivery: Delivery | None = None,
    ):
        self.repository = repository
        self.management = ManagementService(repository)
        self.clock = clock or (lambda: datetime.now(UTC))
        self.delivery = delivery or MockDelivery()

    @staticmethod
    def recovery(tx: UnitOfWork, point: Record, stale: Record, now: datetime) -> Record | None:
        """Fresh reporting after a recorded stale episode, never physical ON proof."""
        bid = point["active_binding_id"]
        if not bid or stale["binding_id"] != bid:
            return None
        binding = tx.get("deviceBindings", bid)
        if not binding:
            return None
        source = binding_source(binding)
        epoch = tx.get(epoch_collection(source), binding["energy_epoch"])
        if not epoch or epoch["blocked"] or not epoch.get("last_checkpoint_id"):
            return None
        reading = tx.get("acceptedReadings", epoch["last_checkpoint_id"])
        if (
            not reading
            or reading["quality"] != "ACCEPTED"
            or reading["binding_id"] != bid
            or reading["monitoring_point_id"] != point["id"]
            or reading["provenance"] != source
            or "STALE" in reading["flags"]
        ):
            return None
        at = datetime.fromisoformat(reading["measured_at"])
        if not 0 <= (now - at).total_seconds() <= FRESH_SECONDS:
            return None
        if at <= datetime.fromisoformat(stale["event_at"]):
            return None
        if source == "PZEM_PILOT":
            stream = tx.get("deviceTelemetryStreams", bid)
            latest = stream.get("latest_event") if stream else None
            if (
                not latest
                or latest["quality"] != "ACCEPTED"
                or latest["sensor_status"] != "VALID"
                or latest["sequence"] != reading["sequence"]
            ):
                return None
        return {
            "reference": digest("reporting-recovery:" + stale["id"]),
            "category": "DEVICE_OR_DATA_QUALITY_FAULT",
            "title": "Reporting observed again",
            "message": "A fresh accepted observation follows the recorded stale episode. "
            "This is not physical supply confirmation or hardware commissioning.",
            "source": "REPORTING_RECOVERY",
            "event_at": at.isoformat(),
            "data_origin": binding_origin(binding),
            "reading_id": reading["id"],
        }

    def refresh(
        self,
        actor: Principal,
        point: str,
        source: str,
        cursor: str | None = None,
        *,
        demonstration: Record | None = None,
    ) -> Record:
        now = self.clock().astimezone(UTC).isoformat()

        def write(tx: UnitOfWork) -> Record:
            current = self.management.authorized(tx, actor, "monitoring_point", point)
            candidates: list[Record] = []
            next_cursor = None
            if source == "RULE_ALERTS":
                rows = tx.find(
                    "alertEvents", {"monitoring_point_id": point}, limit=11, after=cursor
                )
                next_cursor = rows[9]["id"] if len(rows) > 10 else None
                for row in rows[:10]:
                    kind, title = ALERTS[row["rule"]]
                    candidates.append(
                        {
                            "reference": row["id"],
                            "category": kind,
                            "title": title,
                            "message": "Historical detection; review the scoped alert evidence. "
                            "Not proof of danger, an appliance or physical supply state.",
                            "source": "RULE_ALERT",
                            "event_at": row["event_at"],
                            "data_origin": row.get("data_origin", "UNVERIFIED"),
                        }
                    )
                    if row["rule"] == "STALE_REPORTING":
                        recovery = self.recovery(tx, current, row, datetime.fromisoformat(now))
                        if recovery:
                            candidates.append(recovery)
            elif source == "ANALYSIS":
                # One bounded run/page; at most76 causal daily anomaly events/run.
                rows = tx.find(
                    "analysisRuns", {"monitoring_point_id": point}, limit=2, after=cursor
                )
                next_cursor = rows[0]["id"] if len(rows) > 1 else None
                for row in rows[:1]:
                    if (
                        row["advisory_only"] is not True
                        or row["non_posting"] is not True
                        or not isinstance(row["anomalies"], list)
                        or len(row["anomalies"]) > 76
                    ):
                        raise AppError(
                            "INVALID_NOTIFICATION_SOURCE", "Invalid analysis evidence.", 503
                        )
                    for anomaly in row["anomalies"]:
                        if anomaly.get("category") != "STATISTICAL_ANOMALY":
                            raise AppError(
                                "INVALID_NOTIFICATION_SOURCE", "Invalid anomaly category.", 503
                            )
                        reference = digest(
                            json.dumps(
                                [
                                    point,
                                    row["binding_id"],
                                    {k: v for k, v in anomaly.items() if k != "index"},
                                ],
                                sort_keys=True,
                                separators=(",", ":"),
                            )
                        )
                        candidates.append(
                            {
                                "reference": reference,
                                "category": "STATISTICAL_ANOMALY",
                                "title": "Unusual observed daily usage",
                                "message": "Rolling median/MAD: review observed usage on "
                                + anomaly["date"]
                                + ". Statistical advice; not a fault or appliance diagnosis.",
                                "source": "STATISTICAL_ANALYSIS",
                                "event_at": anomaly["date"],
                                "data_origin": row["data_origin"],
                            }
                        )
            elif source == "CONTROL_DEMO":
                if demonstration and demonstration.get("available"):
                    if (
                        demonstration.get("non_posting") is not True
                        or demonstration.get("physically_confirmed_supply") != "UNKNOWN"
                        or demonstration.get("monitoring_point_id") != point
                    ):
                        raise AppError("INVALID_NOTIFICATION_SOURCE", "Invalid demo evidence.", 503)
                    for index, event in enumerate(demonstration["history"][:250]):
                        if event["kind"] not in DEMO:
                            continue
                        reference = digest(
                            f"demo:{demonstration['session_id']}:{index}:"
                            + json.dumps(event, sort_keys=True, separators=(",", ":"))
                        )
                        candidates.append(
                            {
                                "reference": reference,
                                "category": "SYNTHETIC_DEMONSTRATION",
                                "title": DEMO[event["kind"]],
                                "message": "Fictional scenario only. No wallet posting or physical "
                                "electricity command occurred; physical supply stays unknown.",
                                "source": "SYNTHETIC_CONTROL_DEMO",
                                "event_at": None,
                                "data_origin": "SYNTHETIC_TEST",
                            }
                        )
                candidates.sort(key=lambda row: row["reference"])
                candidates = [
                    row for row in candidates if cursor is None or row["reference"] > cursor
                ]
                next_cursor = candidates[9]["reference"] if len(candidates) > 10 else None
                candidates = candidates[:10]
            else:
                raise AppError("INVALID_SOURCE", "Unsupported notification source.", 422)
            created = []
            # Gather all reads before writes; no delivery inside a retried callback.
            pending = []
            seen = set()
            for event in candidates:
                identifier = digest(
                    f"notification:{point}:{actor.uid}:{event['source']}:{event['reference']}"
                )
                if identifier in seen:
                    continue
                seen.add(identifier)
                if tx.get("notificationIntents", identifier) is None:
                    pending.append(
                        {
                            **event,
                            "id": identifier,
                            "monitoring_point_id": point,
                            "recipient_uid": actor.uid,
                            "created_at": now,
                            "read_at": None,
                            "channel": "MOCK_ONLY",
                            "delivery_status": "READY",
                            "push_state": "READY",
                            "attempts": 0,
                            "next_attempt_at": None,
                            "lease_token": None,
                            "lease_expires_at": None,
                            "receipt": None,
                        }
                    )
            for value in pending:
                tx.create("notificationIntents", value["id"], value)
                created.append(value["id"])
            return {
                "created": created,
                "next_cursor": next_cursor,
                "source": source,
                "external_delivery": False,
                "workflow": "EXPLICIT_BOUNDED_PULL_NOT_SCHEDULED_PUSH",
            }

        return self.repository.run(write)

    @staticmethod
    def public(row: Record) -> Record:
        return {
            k: v
            for k, v in row.items()
            if k not in {"recipient_uid", "lease_token"} and not k.startswith("push_")
        }

    def mine(self, tx: UnitOfWork, actor: Principal, point: str, identifier: str) -> Record:
        self.management.authorized(tx, actor, "monitoring_point", point)
        row = tx.get("notificationIntents", identifier)
        if not row or row["recipient_uid"] != actor.uid or row["monitoring_point_id"] != point:
            raise AppError("NOT_FOUND", "Notification unavailable.", 404)
        return row

    def list(self, actor: Principal, point: str, limit: int, cursor: str | None) -> Record:
        if not 1 <= limit <= 50:
            raise AppError("INVALID_LIMIT", "Use at most50 notifications/page.", 422)

        def read(tx: UnitOfWork) -> Record:
            self.management.authorized(tx, actor, "monitoring_point", point)
            rows = tx.find(
                "notificationIntents",
                {"monitoring_point_id": point, "recipient_uid": actor.uid},
                limit=limit + 1,
                after=cursor,
            )
            return {
                "items": [self.public(row) for row in rows[:limit]],
                "next_cursor": rows[limit - 1]["id"] if len(rows) > limit else None,
                "order": "STABLE_EVENT_ID_NOT_CHRONOLOGICAL",
                "external_delivery": False,
            }

        return self.repository.run(read)

    def mark_read(self, actor: Principal, point: str, identifier: str) -> Record:
        now = self.clock().astimezone(UTC).isoformat()

        def write(tx: UnitOfWork) -> Record:
            row = self.mine(tx, actor, point, identifier)
            value = {**row, "read_at": row["read_at"] or now}
            tx.put("notificationIntents", identifier, value)
            return self.public(value)

        return self.repository.run(write)

    def deliver(self, actor: Principal, point: str, identifier: str) -> Record:
        now = self.clock().astimezone(UTC)
        lease = uuid4().hex

        def claim(tx: UnitOfWork) -> Record:
            row = self.mine(tx, actor, point, identifier)
            if row["channel"] != "MOCK_ONLY":
                raise AppError("DELIVERY_DISABLED", "Only local mock delivery is allowed.", 409)
            if row["delivery_status"] == "SIMULATED_DELIVERED":
                return row
            if row["lease_expires_at"] and datetime.fromisoformat(row["lease_expires_at"]) > now:
                raise AppError("DELIVERY_PENDING", "Mock attempt still pending.", 409, True)
            if row["attempts"] >= 3:
                raise AppError("DELIVERY_EXHAUSTED", "Three bounded mock attempts exhausted.", 409)
            if row["next_attempt_at"] and datetime.fromisoformat(row["next_attempt_at"]) > now:
                raise AppError("DELIVERY_BACKOFF", "Wait before retrying mock delivery.", 409, True)
            value = {
                **row,
                "delivery_status": "IN_FLIGHT",
                "attempts": row["attempts"] + 1,
                "lease_token": lease,
                "lease_expires_at": (now + timedelta(seconds=30)).isoformat(),
            }
            tx.put("notificationIntents", identifier, value)
            return value

        claimed = self.repository.run(claim)
        if claimed["delivery_status"] == "SIMULATED_DELIVERED":
            return self.public(claimed)
        # Intentionally outside both transactions. No FCM or real transport adapter.
        receipt = None
        try:
            receipt = self.delivery.send(identifier)
        except (TimeoutError, ConnectionError):
            pass

        def finish(tx: UnitOfWork) -> Record:
            row = self.mine(tx, actor, point, identifier)
            if row["lease_token"] != lease:
                raise AppError("DELIVERY_LEASE_CHANGED", "Refresh mock delivery state.", 409)
            value = {
                **row,
                "delivery_status": "SIMULATED_DELIVERED" if receipt else "FAILED",
                "receipt": receipt,
                "lease_token": None,
                "lease_expires_at": None,
                "next_attempt_at": None
                if receipt
                else (now + timedelta(seconds=2 ** row["attempts"])).isoformat(),
            }
            tx.put("notificationIntents", identifier, value)
            return self.public(value)

        return self.repository.run(finish)

    def global_inbox(self, actor: Principal, limit: int, cursor: str | None) -> Record:
        from eazy.notifications.events import materialize

        materialize(self.repository)

        def read(tx: UnitOfWork) -> Record:
            rows = tx.find(
                "notificationIntents", {"recipient_uid": actor.uid}, limit=limit + 1, after=cursor
            )
            page = self.management.page(rows, limit)
            visible = []
            scope_access: dict[tuple[str, str], bool] = {}
            for row in page["items"]:
                if row.get("property_id"):
                    scope = ("property", row["property_id"])
                elif row.get("monitoring_point_id"):
                    scope = ("monitoring_point", row["monitoring_point_id"])
                else:
                    visible.append(self.public(row))
                    continue
                if scope in scope_access:
                    if scope_access[scope]:
                        visible.append(self.public(row))
                    continue
                try:
                    if scope[0] == "property":
                        self.management.property(tx, actor, scope[1])
                    else:
                        self.management.authorized(tx, actor, scope[0], scope[1])
                    scope_access[scope] = True
                    visible.append(self.public(row))
                except AppError as error:
                    if error.status not in {403, 404}:
                        raise
                    scope_access[scope] = False
            page["items"] = visible
            page["external_delivery"] = False
            return page

        return self.repository.run(read)

    def global_read(self, actor: Principal, identifier: str) -> Record:
        def write(tx: UnitOfWork) -> Record:
            row = self.management.required(tx, "notificationIntents", identifier)
            if row["recipient_uid"] != actor.uid:
                raise AppError("NOT_FOUND", "Notification was not found.", 404)
            if row.get("property_id"):
                self.management.property(tx, actor, row["property_id"])
            elif row.get("monitoring_point_id"):
                self.management.authorized(
                    tx, actor, "monitoring_point", row["monitoring_point_id"]
                )
            value = {**row, "read_at": row.get("read_at") or self.clock().isoformat()}
            tx.put("notificationIntents", identifier, value)
            return self.public(value)

        return self.repository.run(write)

    def push_preference(self, actor: Principal, enabled: bool | None = None) -> Record:
        key = digest("push-preference:" + actor.uid)

        def access(tx: UnitOfWork) -> Record:
            row = tx.get("notificationPushPreferences", key)
            if enabled is not None:
                row = {
                    "id": key,
                    "recipient_uid": actor.uid,
                    "enabled": enabled,
                    "updated_at": self.clock().isoformat(),
                }
                tx.put("notificationPushPreferences", key, row)
            return {"enabled": bool(row and row["enabled"]), "external_delivery": False}

        return self.repository.run(access)

    def push_preview(self, actor: Principal, limit: int, cursor: str | None) -> Record:
        """Provider-ready payloads for every permitted notification category.

        Local preview never contacts a push provider or claims delivery.
        """
        if not self.push_preference(actor)["enabled"]:
            return {"items": [], "next_cursor": None, "external_delivery": False}
        page = self.global_inbox(actor, limit, cursor)
        return {
            **page,
            "items": [
                {
                    "id": row["id"],
                    "title": row["title"],
                    "category": row["category"],
                    "data": {"notification_id": row["id"], "route": "notifications"},
                }
                for row in page["items"]
                if row.get("read_at") is None
            ],
            "external_delivery": False,
        }
