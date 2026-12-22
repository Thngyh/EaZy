"""Trusted isolated simulation runner; never accepts an approval actor from a client."""

from collections.abc import Callable

from eazy.domain import Principal, Role
from eazy.management.ports import Record
from eazy.wallets.service import WalletService


def verify_demo_payment(
    service: WalletService,
    operation_id: str,
    verifier: Principal,
    resolve_role: Callable[[str], Role | None],
    *,
    approve: bool = True,
) -> Record:
    service.admin(verifier)
    return service.decide(
        verifier,
        operation_id,
        approve,
        {"idempotency_key": "demo-verification-" + operation_id, "reason": "Isolated Demo payment"},
        resolve_role,
    )


def drain_demo_payments(
    service: WalletService,
    verifier: Principal,
    resolve_role: Callable[[str], Role | None],
    budget: int = 10,
) -> int:
    """Caller must authenticate the independent verifier before entering this boundary."""
    service.admin(verifier)
    operations = service.run(
        verifier,
        lambda tx, now: tx.find(
            "walletOperations",
            {"operation_type": "topup", "status": "pending", "demo_payment_confirmed": True},
            limit=min(max(budget, 1), 50),
        ),
    )
    processed = 0
    for op in operations:
        if op.get("demo_payment_confirmed"):
            verify_demo_payment(service, op["id"], verifier, resolve_role)
            processed += 1
    return processed
