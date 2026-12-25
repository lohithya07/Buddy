"""Analytics endpoints: dashboard summary and Money Mirror insights."""

from __future__ import annotations

import sqlite3
from datetime import timedelta

from fastapi import APIRouter, Depends, Query

from ..analytics.calculations import (
    category_totals,
    daily_totals,
    in_range,
    month_window,
    rupees,
    total_paise,
    week_totals,
)
from ..analytics.insights import build_insights
from ..analytics.reflection import build_reflection
from ..analytics.whatif import simulate
from ..config import today_local
from ..database.db import get_db
from ..schemas.analytics import (
    CategoryTotal,
    DailyTotal,
    InsightOut,
    InsightsOut,
    SummaryOut,
    Totals,
    WeekWindow,
)
from ..schemas.planning import ReflectionOut, WhatIfOut, WhatIfRequest
from ..schemas.transaction import row_to_out
from .transactions import resolve_category

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def _public_week(week: dict) -> WeekWindow:
    return WeekWindow(**{k: v for k, v in week.items() if not k.startswith("_")})


@router.get("/summary", response_model=SummaryOut)
def summary(
    days: int = Query(default=14, ge=1, le=90),
    conn: sqlite3.Connection = Depends(get_db),
):
    today = today_local()
    rows = conn.execute("SELECT * FROM transactions").fetchall()
    start = today - timedelta(days=days - 1)
    range_rows = in_range(rows, start, today)
    week = week_totals(rows, today)
    month_start, month_end = month_window(today)

    totals = Totals(
        all_time=rupees(total_paise(rows)),
        today=rupees(total_paise(in_range(rows, today, today))),
        this_week=week["total"],
        this_month=rupees(total_paise(in_range(rows, month_start, month_end))),
        range=rupees(total_paise(range_rows)),
    )
    recent = conn.execute(
        "SELECT * FROM transactions ORDER BY occurred_on DESC, id DESC LIMIT 5"
    ).fetchall()

    return SummaryOut(
        as_of=today.isoformat(),
        range={"start_date": start.isoformat(), "end_date": today.isoformat()},
        totals=totals,
        week=_public_week(week),
        by_category=[CategoryTotal(**c) for c in category_totals(range_rows)],
        daily=[DailyTotal(**d) for d in daily_totals(range_rows, start, today)],
        recent=[row_to_out(r) for r in recent],
    )


@router.get("/insights", response_model=InsightsOut)
def insights(conn: sqlite3.Connection = Depends(get_db)):
    today = today_local()
    rows = conn.execute("SELECT * FROM transactions").fetchall()
    result = build_insights(rows, today)
    return InsightsOut(
        as_of=result["as_of"],
        week=_public_week(result["week"]),
        limited_data=result["limited_data"],
        transaction_count=result["transaction_count"],
        insights=[InsightOut(**i) for i in result["insights"]],
    )


@router.post("/whatif", response_model=WhatIfOut)
def whatif(payload: WhatIfRequest, conn: sqlite3.Connection = Depends(get_db)):
    """Hypothetical change: what if I spent ₹X less (or more) each week on a
    category? A plain calculation, not a prediction."""
    category = payload.category.strip()
    if category.lower() != "all":
        category = resolve_category(conn, category)
    else:
        category = "all"
    rows = conn.execute("SELECT * FROM transactions").fetchall()
    result = simulate(rows, today_local(), category, float(payload.change_per_week), payload.weeks)
    return WhatIfOut(**result)


@router.get("/reflection", response_model=ReflectionOut)
def reflection(conn: sqlite3.Connection = Depends(get_db)):
    """This week's Money Mirror: most frequent category, biggest change,
    repeated expenses, a positive note and one practical opportunity."""
    rows = conn.execute("SELECT * FROM transactions").fetchall()
    budgets = conn.execute("SELECT * FROM budgets").fetchall()
    result = build_reflection(rows, today_local(), budgets)
    return ReflectionOut(**result)
