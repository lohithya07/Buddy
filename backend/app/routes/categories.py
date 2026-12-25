"""Category list endpoint."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends

from ..database.db import get_db
from ..schemas.transaction import CategoryOut

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("", response_model=list[CategoryOut])
def list_categories(conn: sqlite3.Connection = Depends(get_db)):
    rows = conn.execute("SELECT name FROM categories ORDER BY sort_order").fetchall()
    return [CategoryOut(name=r["name"]) for r in rows]
