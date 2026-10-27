"""Strict whole-sen contracts. Public RM input is a decimal string, never a float."""

import re
from decimal import Decimal
from typing import Literal

from pydantic import Field

from eazy.domain import AppError
from eazy.management.models import EntityId, Input, Name


def parse_sen(amount: object, maximum: int) -> int:
    if not isinstance(amount, str) or not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,2})?", amount):
        raise AppError(
            "INVALID_AMOUNT", "Use a positive MYR amount with at most two decimals.", 422
        )
    sen = int(Decimal(amount) * 100)
    if not 1 <= sen <= maximum:
        raise AppError("INVALID_AMOUNT", "Amount is outside the simulation limit.", 422)
    return sen


class MoneyRequest(Input):
    amount: str = Field(min_length=1, max_length=12, strict=True)
    currency: Literal["MYR"] = "MYR"
    idempotency_key: str = Field(min_length=16, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")


class TopupRequest(MoneyRequest):
    destination_wallet_id: EntityId


class TransferRequest(MoneyRequest):
    destination_wallet_id: EntityId


class AdjustmentRequest(MoneyRequest):
    direction: Literal["credit", "debit"]
    reason: Name


class DecisionRequest(Input):
    idempotency_key: str = Field(min_length=16, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    reason: str = Field(default="", max_length=500)
