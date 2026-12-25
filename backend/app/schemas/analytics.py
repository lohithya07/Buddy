"""Schemas for analytics responses."""

from __future__ import annotations

from pydantic import BaseModel

from .transaction import TransactionOut


class WeekWindow(BaseModel):
    start: str
    end: str
    total: float
    previous_total: float
    change_pct: float | None


class CategoryTotal(BaseModel):
    category: str
    amount: float
    count: int
    share: float


class DailyTotal(BaseModel):
    date: str
    amount: float


class Totals(BaseModel):
    all_time: float
    today: float
    this_week: float
    this_month: float
    range: float


class SummaryOut(BaseModel):
    as_of: str
    range: dict[str, str]
    totals: Totals
    week: WeekWindow
    by_category: list[CategoryTotal]
    daily: list[DailyTotal]
    recent: list[TransactionOut]


class InsightOut(BaseModel):
    id: str
    type: str  # recurring | change | positive | empty
    title: str
    detail: str
    why_it_matters: str
    evidence_transaction_ids: list[int]
    evidence: list[TransactionOut]
    metric: dict


class InsightsOut(BaseModel):
    as_of: str
    week: WeekWindow
    limited_data: bool
    transaction_count: int
    insights: list[InsightOut]
