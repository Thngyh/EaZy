"""Observe every committed Home Wallet revision, not just periodic samples."""

from eazy.management.ports import Record, UnitOfWork
from eazy.notifications.events import emit


def observe_credit(tx: UnitOfWork, wallet: Record, now: str) -> list[int]:
    key = wallet["id"]
    prior = tx.get("creditAlertStates", key)
    if prior and prior["wallet_version"] == wallet["version"]:
        return [int(value) for value in prior["crossings"]]
    balance = wallet["available_sen"]
    armed = dict(prior["armed"]) if prior else {str(t): True for t in [1500, 1000, 500]}
    crossed = []
    for threshold in [1500, 1000, 500]:
        if balance > threshold:
            armed[str(threshold)] = True
        elif armed[str(threshold)] and (prior is None or prior["balance_sen"] > threshold):
            crossed.append(threshold)
            armed[str(threshold)] = False
    if balance == 0 and (prior is None or prior["balance_sen"] != 0):
        emit(
            tx,
            f"exhausted:{key}:{wallet['version']}",
            "EXHAUSTED_CREDIT",
            "Home Wallet credit is exhausted",
            now,
            property_id=wallet["property_id"],
            target="wallet",
        )
    elif crossed:
        amount = min(crossed)
        emit(
            tx,
            f"credit:{key}:{wallet['version']}",
            "LOW_BALANCE",
            f"Home Wallet credit is at or below RM{amount // 100}.{amount % 100:02}",
            now,
            property_id=wallet["property_id"],
            target="wallet",
        )
    tx.put(
        "creditAlertStates",
        key,
        {
            "id": key,
            "wallet_version": wallet["version"],
            "balance_sen": balance,
            "armed": armed,
            "crossings": crossed,
        },
    )
    return crossed
