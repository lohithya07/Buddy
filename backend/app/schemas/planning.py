"""Schemas for Phase 5: goals, spending plans, what-if, weekly reflection."""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .transaction import MAX_AMOUNT, TransactionOut


def _clean(value: str) -> str:
    return " ".join(value.split())


# --------------------------------------------------------------------------- #
# Savings goals
# --------------------------------------------------------------------------- #

class GoalCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    target: Decimal = Field(gt=0, le=MAX_AMOUNT)
    target_date: date | None = None

    @field_validator("name")
    @classmethod
    def _name(cls, value: str) -> str:
        cleaned = _clean(value)
        if not cleaned:
            raise ValueError("Goal name cannot be blank")
        return cleaned

    @field_validator("target")
    @classmethod
    def _target(cls, value: Decimal) -> Decimal:
        value = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if value <= 0:
            raise ValueError("Target must be greater than zero")
        return value


class GoalUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    target: Decimal | None = Field(default=None, gt=0, le=MAX_AMOUNT)
    target_date: date | None = None

    @field_validator("name")
    @classmethod
    def _name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = _clean(value)
        if not cleaned:
            raise ValueError("Goal name cannot be blank")
        return cleaned

    @field_validator("target")
    @classmethod
    def _target(cls, value: Decimal | None) -> Decimal | None:
        if value is None:
            return None
        value = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if value <= 0:
            raise ValueError("Target must be greater than zero")
        return value


class GoalContribute(BaseModel):
    amount: Decimal = Field(gt=0, le=MAX_AMOUNT)


class GoalOut(BaseModel):
    id: int
    name: str
    target: float
    saved: float
    remaining: float
    progress_pct: int
    achieved: bool
    target_date: date | None
    created_at: str
    updated_at: str


# --------------------------------------------------------------------------- #
# Plan vs Reality
# --------------------------------------------------------------------------- #

class BudgetSet(BaseModel):
    amount: Decimal = Field(gt=0, le=MAX_AMOUNT)


class BudgetOut(BaseModel):
    category: str
    planned: float
    spent: float
    remaining: float
    share: float  # spent / planned; above 1 means over plan
    status: Literal["on_track", "near", "over"]
    record_count: int


class UnplannedOut(BaseModel):
    category: str
    spent: float


class BudgetsOut(BaseModel):
    month: str  # "2026-12"
    month_label: str  # "December 2026"
    start: str
    end: str
    total_planned: float
    total_spent: float
    items: list[BudgetOut]
    unplanned: list[UnplannedOut]


# --------------------------------------------------------------------------- #
# What-If simulator
# --------------------------------------------------------------------------- #

class WhatIfRequest(BaseModel):
    category: str = Field(default="all", max_length=40)  # "all" or a category name
    change_per_week: Decimal = Field(ge=-1000000, le=1000000)  # rupees; negative = spend less
    weeks: int = Field(default=4, ge=1, le=52)


class WhatIfOut(BaseModel):
    category: str
    weeks: int
    change_per_week: float
    baseline_weekly: float
    baseline_total: float
    projected_weekly: float
    projected_total: float
    difference: float  # projected - baseline; negative means a hypothetical saving
    capped: bool  # true when the change would push weekly spending below zero
    basis: dict
    disclaimer: str


# --------------------------------------------------------------------------- #
# Weekly reflection
# --------------------------------------------------------------------------- #

class MostFrequentOut(BaseModel):
    category: str
    count: int
    amount: float
    share: float
    evidence_transaction_ids: list[int]
    evidence: list[TransactionOut]


class OpportunityOut(BaseModel):
    title: str
    detail: str
    action: Literal["whatif", "plan"] | None = None
    metric: dict


class ReflectionOut(BaseModel):
    as_of: str
    week: dict
    limited_data: bool
    transaction_count: int
    most_frequent: MostFrequentOut | None
    biggest_change: dict | None
    repeated: list[dict]
    positive: dict | None
    opportunity: OpportunityOut
