"""Plan vs Reality: monthly spending plans per category."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from ..analytics.planning import build_plan_vs_reality
from ..config import today_local
from ..database.db import get_db
from ..schemas.planning import BudgetOut, BudgetSet, BudgetsOut
from ..schemas.transaction import DeletedOut, to_paise, utc_now_iso
from .transactions import resolve_category

router = APIRouter(prefix="/api/budgets", tags=["budgets"])


def _overview(conn: sqlite3.Connection) -> dict:
    rows = conn.execute("SELECT * FROM transactions").fetchall()
    budgets = conn.execute("SELECT * FROM budgets").fetchall()
    return build_plan_vs_reality(rows, today_local(), budgets)


@router.get("", response_model=BudgetsOut)
def get_budgets(conn: sqlite3.Connection = Depends(get_db)):
    """This month's plans compared with recorded spending so far."""
    return BudgetsOut(**_overview(conn))


@router.put("/{category}", response_model=BudgetOut)
def set_budget(
    category: str, payload: BudgetSet, conn: sqlite3.Connection = Depends(get_db)
):
    """Create or replace the monthly plan for one category."""
    canonical = resolve_category(conn, category)
    conn.execute(
        """
        INSERT INTO budgets (category, amount_paise, updated_at) VALUES (?, ?, ?)
        ON CONFLICT(category) DO UPDATE SET
            amount_paise = excluded.amount_paise,
            updated_at = excluded.updated_at
        """,
        (canonical, to_paise(payload.amount), utc_now_iso()),
    )
    overview = _overview(conn)
    item = next(i for i in overview["items"] if i["category"] == canonical)
    return BudgetOut(**item)


@router.delete("/{category}", response_model=DeletedOut)
def delete_budget(category: str, conn: sqlite3.Connection = Depends(get_db)):
    canonical = resolve_category(conn, category)
    cursor = conn.execute("DELETE FROM budgets WHERE category = ?", (canonical,))
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="No plan is set for that category.")
    return DeletedOut(deleted=cursor.rowcount)
