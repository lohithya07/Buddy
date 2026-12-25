"""SQLite access layer: schema, seeding, and a small session helper."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Iterator

from ..config import get_settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    description TEXT NOT NULL,
    amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
    category TEXT NOT NULL REFERENCES categories(name) ON UPDATE CASCADE,
    occurred_on TEXT NOT NULL,              -- YYYY-MM-DD, the user's local date
    created_at TEXT NOT NULL,               -- ISO 8601 UTC
    source TEXT NOT NULL DEFAULT 'manual'   -- manual | ai | voice | demo
);

CREATE INDEX IF NOT EXISTS idx_transactions_occurred_on ON transactions(occurred_on);

CREATE TABLE IF NOT EXISTS preferences (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- Phase 5: savings goals (a manual goal tracker, not a bank product)
CREATE TABLE IF NOT EXISTS goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    target_paise INTEGER NOT NULL CHECK (target_paise > 0),
    saved_paise INTEGER NOT NULL DEFAULT 0 CHECK (saved_paise >= 0),
    target_date TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Phase 5: monthly spending plans, one per category
CREATE TABLE IF NOT EXISTS budgets (
    category TEXT PRIMARY KEY REFERENCES categories(name) ON UPDATE CASCADE,
    amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
    updated_at TEXT NOT NULL
);
"""

# The eight default categories from the blueprint, in display order.
DEFAULT_CATEGORIES = [
    "Food",
    "Transport",
    "Education",
    "Shopping",
    "Entertainment",
    "Healthcare",
    "Bills",
    "Other",
]


def connect() -> sqlite3.Connection:
    settings = get_settings()
    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    # check_same_thread=False: FastAPI may run a sync dependency and the endpoint
    # on different threadpool threads. One connection is still used by one
    # request at a time, so this is safe.
    conn = sqlite3.connect(settings.database_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        conn.executemany(
            "INSERT OR IGNORE INTO categories (name, sort_order) VALUES (?, ?)",
            [(name, i) for i, name in enumerate(DEFAULT_CATEGORIES)],
        )
        conn.commit()
    finally:
        conn.close()


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: one connection per request."""
    with db_session() as conn:
        yield conn
