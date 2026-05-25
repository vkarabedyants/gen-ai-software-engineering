"""Pydantic models for transactions."""
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator, ConfigDict

from .validators import is_valid_account, is_valid_currency


class TransactionType(str, Enum):
    deposit = "deposit"
    withdrawal = "withdrawal"
    transfer = "transfer"


class TransactionStatus(str, Enum):
    pending = "pending"
    completed = "completed"
    failed = "failed"


def _validate_amount(value: float) -> float:
    if value is None:
        raise ValueError("Amount is required")
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError("Amount must be a number")
    if value <= 0:
        raise ValueError("Amount must be a positive number")
    # Enforce max 2 decimal places via Decimal exponent inspection.
    d = Decimal(str(value)).normalize()
    exponent = d.as_tuple().exponent
    if isinstance(exponent, int) and exponent < -2:
        raise ValueError("Amount must have at most 2 decimal places")
    return float(value)


class TransactionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fromAccount: Optional[str] = None
    toAccount: Optional[str] = None
    amount: float
    currency: str
    type: TransactionType

    @field_validator("amount")
    @classmethod
    def _amount_check(cls, v: float) -> float:
        return _validate_amount(v)

    @field_validator("currency")
    @classmethod
    def _currency_check(cls, v: str) -> str:
        if not is_valid_currency(v):
            raise ValueError("Invalid currency code")
        return v.upper()

    @field_validator("fromAccount", "toAccount")
    @classmethod
    def _account_format(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        if not is_valid_account(v):
            raise ValueError("Account must match format ACC-XXXXX (alphanumeric, min 5 chars)")
        return v


class Transaction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    fromAccount: Optional[str] = None
    toAccount: Optional[str] = None
    amount: float
    currency: str
    type: TransactionType
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: TransactionStatus = TransactionStatus.completed
