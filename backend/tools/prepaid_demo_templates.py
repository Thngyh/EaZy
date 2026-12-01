"""Local operator test adapter for30/10% PRESENTATION, never threshold evaluation.

No credit denominator, cycle, crossing, re-arm, Auto Transfer or financial rule
is implemented. These fixed examples exercise the existing scoped inbox contract.
No normal application endpoint imports or exposes this development-only helper.
"""

from datetime import UTC, datetime

from eazy.config import Settings
from eazy.domain import AppError, Principal
from eazy.management.ports import ManagementRepository, Record, UnitOfWork
from eazy.management.service import ManagementService, digest


def seed_templates(
    settings: Settings, repository: ManagementRepository, actor: Principal, point: str
) -> Record:
    settings.validate_profile()
    if (
        settings.environment not in {"development", "test"}
        or not settings.use_emulators
        or settings.project_id != "demo-eazy-local"
        or settings.analysis_enabled is not True
    ):
        raise ValueError("Presentation fixtures require explicit Local analysis/demo emulators")
    management = ManagementService(repository)
    now = datetime.now(UTC).isoformat()

    def write(tx: UnitOfWork) -> Record:
        current = management.authorized(tx, actor, "monitoring_point", point)
        if current["prepaid_enabled"] is not True:
            raise AppError(
                "DEMO_PREPAID_DISABLED", "Use an explicit prepaid demonstration point.", 409
            )
        pending = []
        for percent in (30, 10):
            identifier = digest(f"credit-template-v1:{point}:{actor.uid}:{percent}")
            if tx.get("notificationIntents", identifier) is not None:
                continue
            pending.append(
                {
                    "id": identifier,
                    "monitoring_point_id": point,
                    "recipient_uid": actor.uid,
                    "reference": identifier,
                    "category": "SYNTHETIC_DEMONSTRATION",
                    "title": f"Fictional {percent}% low-credit message",
                    "message": "Presentation example only. Reference cycle and denominator "
                    "are unapproved; no threshold is evaluated. No wallet or physical change.",
                    "source": "LOCAL_CREDIT_TEMPLATE_PRESENTATION_V1",
                    "data_origin": "SYNTHETIC_TEST",
                    "event_at": None,
                    "created_at": now,
                    "read_at": None,
                    "channel": "MOCK_ONLY",
                    "delivery_status": "READY",
                    "attempts": 0,
                    "next_attempt_at": None,
                    "lease_token": None,
                    "lease_expires_at": None,
                    "receipt": None,
                    "template_percent_label": percent,
                    "credit_percent": None,
                    "reference_cycle": "UNAPPROVED_NOT_EVALUATED",
                    "automated_threshold_evaluated": False,
                }
            )
        for value in pending:
            tx.create("notificationIntents", value["id"], value)
        return {"created": [row["id"] for row in pending], "real_threshold_evaluation": False}

    return repository.run(write)
