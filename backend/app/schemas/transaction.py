"""Schemas for transactions and categories."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

# ₹1 crore. Anything above this is almost certainly a typo.
MAX_AMOUNT = Decimal("10000000.00")


def to_paise(amount: Decimal) -> int:
    """Convert rupees (Decimal) to integer paise, rounding half up."""
    return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _clean_text(value: str) -> str:
    return " ".join(value.split())


class TransactionFields(BaseModel):
    description: str = Field(min_length=1, max_length=120)
    amount: Decimal = Field(gt=0, le=MAX_AMOUNT)
    category: str = Field(min_length=1, max_length=40)
    occurred_on: date | None = None

    @field_validator("description")
    @classmethod
    def _description(cls, value: str) -> str:
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("Description cannot be blank")
        return cleaned

    @field_validator("amount")
    @classmethod
    def _amount(cls, value: Decimal) -> Decimal:
        value = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if value <= 0:
            raise ValueError("Amount must be greater than zero")
        return value

    @field_validator("category")
    @classmethod
    def _category(cls, value: str) -> str:
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("Category cannot be blank")
        return cleaned


class TransactionCreate(TransactionFields):
    pass


class TransactionUpdate(BaseModel):
    description: str | None = Field(default=None, min_length=1, max_length=120)
    amount: Decimal | None = Field(default=None, gt=0, le=MAX_AMOUNT)
    category: str | None = Field(default=None, min_length=1, max_length=40)
    occurred_on: date | None = None

    @field_validator("description")
    @classmethod
    def _description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("Description cannot be blank")
        return cleaned

    @field_validator("amount")
    @classmethod
    def _amount(cls, value: Decimal | None) -> Decimal | None:
        if value is None:
            return None
        value = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if value <= 0:
            raise ValueError("Amount must be greater than zero")
        return value

    @field_validator("category")
    @classmethod
    def _category(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = _clean_text(value)
        if not cleaned:
            raise ValueError("Category cannot be blank")
        return cleaned


class TransactionBulkCreate(BaseModel):
    items: list[TransactionCreate] = Field(min_length=1, max_length=50)
    source: Literal["manual", "ai", "voice"] = "manual"


class TransactionOut(BaseModel):
    id: int
    description: str
    amount: float
    category: str
    occurred_on: date
    created_at: str
    source: str


class TransactionListOut(BaseModel):
    items: list[TransactionOut]
    total: int
    limit: int
    offset: int


class CategoryOut(BaseModel):
    name: str


class DeletedOut(BaseModel):
    deleted: int


def row_to_out(row) -> TransactionOut:
    """sqlite3.Row -> TransactionOut (paise -> rupees)."""
    return TransactionOut(
        id=row["id"],
        description=row["description"],
        amount=round(row["amount_paise"] / 100, 2),
        category=row["category"],
        occurred_on=date.fromisoformat(row["occurred_on"]),
        created_at=row["created_at"],
        source=row["source"],
    )


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
