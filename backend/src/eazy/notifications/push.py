"""Consent-scoped, bounded delivery of durable inbox events through FCM."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol
from uuid import uuid4

from firebase_admin import messaging

from eazy.domain import AppError, Principal, Role
from eazy.management.ports import ManagementRepository, Record, UnitOfWork
from eazy.management.service import ManagementService, digest


class PushSender(Protocol):
    def __call__(self, token: str, notification_id: str) -> str: ...


def register_device(
    repository: ManagementRepository, actor: Principal, token: str, enabled: bool
) -> None:
    key = digest("fcm-device:" + token)

    def write(tx: UnitOfWork) -> None:
        previous = tx.get("notificationPushDevices", key)
        if not enabled and (not previous or previous["recipient_uid"] != actor.uid):
            return
        tx.put(
            "notificationPushDevices",
            key,
            {
                "id": key,
                "recipient_uid": actor.uid,
                "token": token,
                "enabled": enabled,
                "updated_at": datetime.now(UTC).isoformat(),
            },
        )

    repository.run(write)


def fcm_sender(firebase_app: Any) -> PushSender:
    def send(token: str, notification_id: str) -> str:
        # The device is not trusted to remain signed in as the original recipient.
        # Sensitive property and financial data remain in the authorized inbox.
        return str(
            messaging.send(
                messaging.Message(
                    token=token,
                    notification=messaging.Notification(
                        title="EaZy", body="You have a new notification. Open EaZy to view it."
                    ),
                    data={
                        "notification_id": notification_id,
                        "route": "notifications",
                    },
                    android=messaging.AndroidConfig(
                        priority="high",
                        notification=messaging.AndroidNotification(tag=notification_id),
                    ),
                ),
                app=firebase_app,
            )
        )

    return send


class PushWorker:
    def __init__(
        self,
        repository: ManagementRepository,
        resolve_role: Callable[[str], Role | None],
        send: PushSender,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.repository, self.resolve_role, self.send = repository, resolve_role, send
        self.management = ManagementService(repository)
        self.clock = clock or (lambda: datetime.now(UTC))

    def _claim(
        self, tx: UnitOfWork, identifier: str, actor: Principal | None, now: datetime, lease: str
    ) -> list[Record]:
        current = tx.get("notificationIntents", identifier)
        if not current:
            return []
        if current.get("push_state") == "IN_FLIGHT":
            if current.get("push_claimed_at", "") > (now - timedelta(minutes=5)).isoformat():
                return []
        elif current.get("push_state") != "READY":
            return []
        if current.get("push_after") and current["push_after"] > now.isoformat():
            return []
        if current.get("push_attempts", 0) >= 3:
            tx.put("notificationIntents", identifier, {**current, "push_state": "FAILED"})
            return []
        devices: list[Record] = []
        preference = tx.get(
            "notificationPushPreferences", digest("push-preference:" + current["recipient_uid"])
        )
        if actor and preference and preference["enabled"] and not current.get("read_at"):
            try:
                if current.get("property_id"):
                    self.management.property(tx, actor, current["property_id"])
                elif current.get("monitoring_point_id"):
                    self.management.authorized(
                        tx, actor, "monitoring_point", current["monitoring_point_id"]
                    )
                devices = [
                    device
                    for device in tx.find(
                        "notificationPushDevices",
                        {"recipient_uid": actor.uid, "enabled": True},
                        limit=10,
                    )
                    if device["id"] not in current.get("push_delivered_devices", [])
                ]
            except AppError as error:
                if error.status not in {403, 404}:
                    raise
        tx.put(
            "notificationIntents",
            identifier,
            {
                **current,
                "push_state": "IN_FLIGHT"
                if devices
                else "SENT"
                if current.get("push_delivered_devices")
                else "SKIPPED",
                "push_attempts": current.get("push_attempts", 0) + 1,
                "push_claimed_at": now.isoformat(),
                "push_lease": lease,
            },
        )
        return devices

    def _active(self, tx: UnitOfWork, identifier: str, lease: str, device: Record) -> bool:
        current = tx.get("notificationIntents", identifier)
        registered = tx.get("notificationPushDevices", device["id"])
        preference = tx.get(
            "notificationPushPreferences", digest("push-preference:" + device["recipient_uid"])
        )
        return bool(
            current
            and current.get("push_lease") == lease
            and registered
            and registered["enabled"]
            and registered["recipient_uid"] == device["recipient_uid"]
            and preference
            and preference["enabled"]
        )

    def drain(self, budget: int = 10) -> int:
        now = self.clock()
        rows = self.repository.run(
            lambda tx: (
                tx.find(
                    "notificationIntents", {"push_state": "READY"}, limit=max(1, min(budget, 20))
                )
                + tx.find(
                    "notificationIntents",
                    {"push_state": "IN_FLIGHT"},
                    limit=max(1, min(budget, 20)),
                )
            )
        )
        delivered = 0
        for row in rows:
            try:
                role = self.resolve_role(row["recipient_uid"])
            except AppError as error:
                if error.status != 401:
                    continue
                role = None
            actor = Principal(row["recipient_uid"], role) if role else None

            lease, identifier = uuid4().hex, str(row["id"])

            def reserve(
                tx: UnitOfWork,
                identifier: str = identifier,
                actor: Principal | None = actor,
                lease: str = lease,
            ) -> list[Record]:
                return self._claim(tx, identifier, actor, now, lease)

            devices = self.repository.run(reserve)
            if not devices:
                continue
            failed = False
            sent: list[str] = []
            for device in devices:
                # A token may have been revoked or re-registered by another account.
                def check_active(
                    tx: UnitOfWork,
                    identifier: str = identifier,
                    lease: str = lease,
                    device: Record = device,
                ) -> bool:
                    return self._active(tx, identifier, lease, device)

                active = self.repository.run(check_active)
                if not active:
                    continue
                try:
                    self.send(device["token"], identifier)
                    sent.append(device["id"])
                    delivered += 1
                except messaging.UnregisteredError:

                    def disable(tx: UnitOfWork, device: Record = device) -> None:
                        latest = tx.get("notificationPushDevices", device["id"])
                        if latest and latest["recipient_uid"] == device["recipient_uid"]:
                            tx.put(
                                "notificationPushDevices",
                                device["id"],
                                {**latest, "enabled": False},
                            )

                    self.repository.run(disable)
                except Exception:
                    # Never log a provider response containing a registration token.
                    failed = True

            def finish(
                tx: UnitOfWork,
                identifier: str = identifier,
                lease: str = lease,
                failed: bool = failed,
                sent: list[str] = sent,
            ) -> None:
                current = tx.get("notificationIntents", identifier)
                if current and current.get("push_lease") == lease:
                    retry = failed and current["push_attempts"] < 3
                    delivered_devices = sorted(
                        set(current.get("push_delivered_devices", []) + sent)
                    )
                    tx.put(
                        "notificationIntents",
                        identifier,
                        {
                            **current,
                            "push_state": "READY"
                            if retry
                            else "FAILED"
                            if failed
                            else "SENT"
                            if delivered_devices
                            else "SKIPPED",
                            "push_delivered_devices": delivered_devices,
                            "push_after": (now + timedelta(minutes=2)).isoformat()
                            if retry
                            else None,
                        },
                    )

            self.repository.run(finish)
        return delivered
