"""Transaction CRUD endpoints."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from ..config import today_local
from ..database.db import get_db
from ..schemas.transaction import (
    DeletedOut,
    TransactionBulkCreate,
    TransactionCreate,
    TransactionListOut,
    TransactionOut,
    TransactionUpdate,
    row_to_out,
    to_paise,
    utc_now_iso,
)

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


def resolve_category(conn: sqlite3.Connection, name: str) -> str:
    """Return the canonical category name, or 422 with the allowed list."""
    row = conn.execute(
        "SELECT name FROM categories WHERE name = ? COLLATE NOCASE", (name.strip(),)
    ).fetchone()
    if row is None:
        allowed = [
            r["name"] for r in conn.execute("SELECT name FROM categories ORDER BY sort_order")
        ]
        raise HTTPException(
            status_code=422,
            detail=f"Unknown category '{name}'. Allowed categories: {', '.join(allowed)}.",
        )
    return row["name"]


def resolve_occurred_on(value: date | None) -> str:
    """Default to today (app timezone); reject dates in the future."""
    day = value or today_local()
    if day > today_local():
        raise HTTPException(status_code=422, detail="occurred_on cannot be in the future.")
    return day.isoformat()


def insert_transaction(
    conn: sqlite3.Connection, payload: TransactionCreate, source: str = "manual"
) -> TransactionOut:
    category = resolve_category(conn, payload.category)
    occurred_on = resolve_occurred_on(payload.occurred_on)
    cursor = conn.execute(
        """
        INSERT INTO transactions (description, amount_paise, category, occurred_on, created_at, source)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            payload.description,
            to_paise(payload.amount),
            category,
            occurred_on,
            utc_now_iso(),
            source,
        ),
    )
    row = conn.execute(
        "SELECT * FROM transactions WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    return row_to_out(row)


def _fetch(conn: sqlite3.Connection, transaction_id: int):
    row = conn.execute(
        "SELECT * FROM transactions WHERE id = ?", (transaction_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    return row


@router.get("", response_model=TransactionListOut)
def list_transactions(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    category: str | None = Query(default=None, max_length=40),
    search: str | None = Query(default=None, max_length=80),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    conn: sqlite3.Connection = Depends(get_db),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="start_date must be on or before end_date.")

    where: list[str] = []
    params: list = []
    if start_date:
        where.append("occurred_on >= ?")
        params.append(start_date.isoformat())
    if end_date:
        where.append("occurred_on <= ?")
        params.append(end_date.isoformat())
    if category:
        where.append("category = ? COLLATE NOCASE")
        params.append(category.strip())
    if search and search.strip():
        escaped = search.strip().lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        where.append("LOWER(description) LIKE ? ESCAPE '\\'")
        params.append(f"%{escaped}%")

    clause = f"WHERE {' AND '.join(where)}" if where else ""
    total = conn.execute(f"SELECT COUNT(*) AS n FROM transactions {clause}", params).fetchone()["n"]
    rows = conn.execute(
        f"""
        SELECT * FROM transactions {clause}
        ORDER BY occurred_on DESC, id DESC
        LIMIT ? OFFSET ?
        """,
        [*params, limit, offset],
    ).fetchall()
    return TransactionListOut(
        items=[row_to_out(r) for r in rows], total=total, limit=limit, offset=offset
    )


@router.post("", response_model=TransactionOut, status_code=201)
def create_transaction(
    payload: TransactionCreate,
    source: Literal["manual", "ai", "voice"] = Query(default="manual"),
    conn: sqlite3.Connection = Depends(get_db),
):
    return insert_transaction(conn, payload, source=source)


@router.post("/bulk", response_model=list[TransactionOut], status_code=201)
def create_transactions(
    payload: TransactionBulkCreate, conn: sqlite3.Connection = Depends(get_db)
):
    """Save several confirmed expenses at once. All or nothing."""
    return [insert_transaction(conn, item, source=payload.source) for item in payload.items]


@router.get("/{transaction_id}", response_model=TransactionOut)
def get_transaction(transaction_id: int, conn: sqlite3.Connection = Depends(get_db)):
    return row_to_out(_fetch(conn, transaction_id))


@router.patch("/{transaction_id}", response_model=TransactionOut)
def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    conn: sqlite3.Connection = Depends(get_db),
):
    row = _fetch(conn, transaction_id)
    provided = payload.model_fields_set

    updates: list[str] = []
    params: list = []
    if "description" in provided and payload.description is not None:
        updates.append("description = ?")
        params.append(payload.description)
    if "amount" in provided and payload.amount is not None:
        updates.append("amount_paise = ?")
        params.append(to_paise(payload.amount))
    if "category" in provided and payload.category is not None:
        updates.append("category = ?")
        params.append(resolve_category(conn, payload.category))
    if "occurred_on" in provided and payload.occurred_on is not None:
        updates.append("occurred_on = ?")
        params.append(resolve_occurred_on(payload.occurred_on))

    if not updates:
        return row_to_out(row)

    conn.execute(
        f"UPDATE transactions SET {', '.join(updates)} WHERE id = ?",
        [*params, transaction_id],
    )
    return row_to_out(_fetch(conn, transaction_id))


@router.delete("/{transaction_id}", response_model=DeletedOut)
def delete_transaction(transaction_id: int, conn: sqlite3.Connection = Depends(get_db)):
    _fetch(conn, transaction_id)
    conn.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
    return DeletedOut(deleted=1)


@router.delete("", response_model=DeletedOut)
def clear_transactions(conn: sqlite3.Connection = Depends(get_db)):
    """Delete every recorded transaction. The frontend asks for confirmation first."""
    count = conn.execute("SELECT COUNT(*) AS n FROM transactions").fetchone()["n"]
    conn.execute("DELETE FROM transactions")
    return DeletedOut(deleted=count)
