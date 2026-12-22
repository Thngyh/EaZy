"""Durable local notification outbox. No external delivery or financial side effects."""

from eazy.management.ports import ManagementRepository, UnitOfWork
from eazy.management.service import digest


def emit(
    tx: UnitOfWork,
    key: str,
    category: str,
    title: str,
    now: str,
    *,
    property_id: str | None = None,
    recipient_uid: str | None = None,
    owner_only: bool = False,
    target: str = "",
) -> None:
    identifier = digest("v2-event:" + key)
    if not tx.get("notificationEvents", identifier):
        tx.create(
            "notificationEvents",
            identifier,
            {
                "id": identifier,
                "category": category,
                "title": title,
                "event_at": now,
                "property_id": property_id,
                "recipient_uid": recipient_uid,
                "owner_only": owner_only,
                "target": target,
                "status": "PENDING",
                "tenant_cursor": None,
                "owner_created": False,
            },
        )


def materialize(repository: ManagementRepository, budget: int = 5) -> int:
    """Bounded, restart-safe fanout after domain commit; new events cannot miss a hash cursor."""

    def advance(tx: UnitOfWork) -> int:
        events = tx.find("notificationEvents", {"status": "PENDING"}, limit=budget)
        created = 0
        for event in events:
            recipients = []
            prop = tx.get("properties", event["property_id"]) if event["property_id"] else None
            cursor = event["tenant_cursor"]
            done = True
            if event["recipient_uid"]:
                recipients = [event["recipient_uid"]]
            elif prop:
                if not event["owner_created"]:
                    recipients.append(prop["owner_uid"])
                if not event["owner_only"]:
                    leases = tx.find(
                        "tenancies",
                        {"property_id": prop["id"], "status": "ACTIVE"},
                        limit=51,
                        after=cursor,
                    )
                    recipients += [
                        lease["tenant_uid"]
                        for lease in leases[:50]
                        if lease["created_at"] <= event["event_at"]
                    ]
                    done = len(leases) <= 50
                    cursor = leases[49]["id"] if not done else None
            for uid in set(recipients):
                key = digest("v2-inbox:" + event["id"] + ":" + uid)
                if not tx.get("notificationIntents", key):
                    tx.create(
                        "notificationIntents",
                        key,
                        {
                            "id": key,
                            "recipient_uid": uid,
                            "property_id": event["property_id"],
                            "category": event["category"],
                            "title": event["title"],
                            "created_at": event["event_at"],
                            "target": event["target"],
                            "read_at": None,
                            "channel": "MOCK_ONLY",
                            "delivery_status": "READY",
                            "external_delivery": False,
                            "push_state": "READY",
                        },
                    )
                    created += 1
            tx.put(
                "notificationEvents",
                event["id"],
                {
                    **event,
                    "status": "DONE" if done else "PENDING",
                    "tenant_cursor": cursor,
                    "owner_created": True,
                },
            )
        return created

    return repository.run(advance)
