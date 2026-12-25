"""Demo data endpoint: synthetic records for 'Explore demo'."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from ..config import today_local
from ..database.db import get_db
from ..services.demo_data import build_demo_transactions

router = APIRouter(prefix="/api/demo", tags=["demo"])


@router.post("/seed")
def seed_demo(conn: sqlite3.Connection = Depends(get_db)):
    """Insert synthetic transactions for the last 14 days. Only when the
    database has no transactions, so real records are never mixed with demo data."""
    existing = conn.execute("SELECT COUNT(*) AS n FROM transactions").fetchone()["n"]
    if existing > 0:
        raise HTTPException(
            status_code=409,
            detail=(
                f"You already have {existing} recorded transactions. Clear them in "
                "Settings first if you want to load the demo data."
            ),
        )
    rows = build_demo_transactions(today_local())
    conn.executemany(
        """
        INSERT INTO transactions (description, amount_paise, category, occurred_on, created_at, source)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    return {"inserted": len(rows)}
