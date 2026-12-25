"""Savings goals: a manual goal tracker (no bank connection, no interest)."""

from __future__ import annotations

import sqlite3
from datetime import date

from fastapi import APIRouter, Depends, HTTPException

from ..config import today_local
from ..database.db import get_db
from ..schemas.planning import GoalContribute, GoalCreate, GoalOut, GoalUpdate
from ..schemas.transaction import DeletedOut, to_paise, utc_now_iso

router = APIRouter(prefix="/api/goals", tags=["goals"])

MAX_SAVED_PAISE = 10_000_000_00  # ₹1 crore, same ceiling as a transaction


def _row_to_goal(row) -> GoalOut:
    target = int(row["target_paise"])
    saved = int(row["saved_paise"])
    remaining = max(0, target - saved)
    progress = min(100, round(saved / target * 100)) if target else 0
    return GoalOut(
        id=row["id"],
        name=row["name"],
        target=round(target / 100, 2),
        saved=round(saved / 100, 2),
        remaining=round(remaining / 100, 2),
        progress_pct=progress,
        achieved=saved >= target,
        target_date=date.fromisoformat(row["target_date"]) if row["target_date"] else None,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _fetch(conn: sqlite3.Connection, goal_id: int):
    row = conn.execute("SELECT * FROM goals WHERE id = ?", (goal_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Goal not found.")
    return row


@router.get("", response_model=list[GoalOut])
def list_goals(conn: sqlite3.Connection = Depends(get_db)):
    rows = conn.execute(
        "SELECT * FROM goals ORDER BY (saved_paise >= target_paise) ASC, id DESC"
    ).fetchall()
    return [_row_to_goal(r) for r in rows]


@router.post("", response_model=GoalOut, status_code=201)
def create_goal(payload: GoalCreate, conn: sqlite3.Connection = Depends(get_db)):
    if payload.target_date is not None and payload.target_date < today_local():
        raise HTTPException(status_code=422, detail="Target date cannot be in the past.")
    now = utc_now_iso()
    cursor = conn.execute(
        """
        INSERT INTO goals (name, target_paise, saved_paise, target_date, created_at, updated_at)
        VALUES (?, ?, 0, ?, ?, ?)
        """,
        (
            payload.name,
            to_paise(payload.target),
            payload.target_date.isoformat() if payload.target_date else None,
            now,
            now,
        ),
    )
    return _row_to_goal(_fetch(conn, cursor.lastrowid))


@router.patch("/{goal_id}", response_model=GoalOut)
def update_goal(goal_id: int, payload: GoalUpdate, conn: sqlite3.Connection = Depends(get_db)):
    row = _fetch(conn, goal_id)
    provided = payload.model_fields_set
    updates: list[str] = []
    params: list = []

    if "name" in provided and payload.name is not None:
        updates.append("name = ?")
        params.append(payload.name)
    if "target" in provided and payload.target is not None:
        updates.append("target_paise = ?")
        params.append(to_paise(payload.target))
    if "target_date" in provided:
        if payload.target_date is not None and payload.target_date < today_local():
            raise HTTPException(status_code=422, detail="Target date cannot be in the past.")
        updates.append("target_date = ?")
        params.append(payload.target_date.isoformat() if payload.target_date else None)

    if not updates:
        return _row_to_goal(row)

    updates.append("updated_at = ?")
    params.append(utc_now_iso())
    conn.execute(f"UPDATE goals SET {', '.join(updates)} WHERE id = ?", [*params, goal_id])
    return _row_to_goal(_fetch(conn, goal_id))


@router.post("/{goal_id}/contribute", response_model=GoalOut)
def contribute_to_goal(
    goal_id: int, payload: GoalContribute, conn: sqlite3.Connection = Depends(get_db)
):
    """Add to the saved amount. Progress is whatever the user records - it is
    not linked to any account."""
    row = _fetch(conn, goal_id)
    saved = int(row["saved_paise"]) + to_paise(payload.amount)
    if saved > MAX_SAVED_PAISE:
        raise HTTPException(
            status_code=422, detail="That would put the goal above ₹1 crore. Check the amount."
        )
    conn.execute(
        "UPDATE goals SET saved_paise = ?, updated_at = ? WHERE id = ?",
        (saved, utc_now_iso(), goal_id),
    )
    return _row_to_goal(_fetch(conn, goal_id))


@router.delete("/{goal_id}", response_model=DeletedOut)
def delete_goal(goal_id: int, conn: sqlite3.Connection = Depends(get_db)):
    _fetch(conn, goal_id)
    conn.execute("DELETE FROM goals WHERE id = ?", (goal_id,))
    return DeletedOut(deleted=1)
