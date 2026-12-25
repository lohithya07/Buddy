"""Synthetic demo data for the 'Explore demo' button. Never real user data."""

from __future__ import annotations

from datetime import date, timedelta

# (days_ago, description, rupees, category)
DEMO_ROWS: list[tuple[int, str, int, str]] = [
    (0, "Lunch in canteen", 90, "Food"),
    (0, "Bus fare", 30, "Transport"),
    (1, "Snacks", 40, "Food"),
    (1, "Xerox of notes", 20, "Education"),
    (2, "Bus fare", 30, "Transport"),
    (2, "Breakfast", 50, "Food"),
    (3, "Movie ticket", 180, "Entertainment"),
    (3, "Snacks", 60, "Food"),
    (4, "Bus fare", 30, "Transport"),
    (4, "Lunch in canteen", 90, "Food"),
    (4, "Stationery", 120, "Education"),
    (5, "Snacks", 50, "Food"),
    (5, "Metro card recharge", 200, "Transport"),
    (6, "Groceries", 260, "Food"),
    (6, "Tea", 20, "Food"),
    (7, "Bus fare", 30, "Transport"),
    (7, "Lunch in canteen", 90, "Food"),
    (7, "Snacks", 40, "Food"),
    (8, "Mobile recharge", 299, "Bills"),
    (8, "Snacks", 50, "Food"),
    (9, "Bus fare", 30, "Transport"),
    (9, "Breakfast", 45, "Food"),
    (10, "Medicines", 150, "Healthcare"),
    (10, "Lunch in canteen", 90, "Food"),
    (11, "Stationery", 60, "Education"),
    (11, "Snacks", 60, "Food"),
    (12, "Movie ticket", 180, "Entertainment"),
    (12, "Tea", 25, "Food"),
    (13, "Lunch in canteen", 90, "Food"),
    (13, "Bus fare", 30, "Transport"),
    (13, "Snacks", 50, "Food"),
]


def build_demo_transactions(today: date) -> list[tuple]:
    """Rows ready for insertion: (description, amount_paise, category, occurred_on, created_at, source)."""
    from ..schemas.transaction import utc_now_iso

    created_at = utc_now_iso()
    return [
        (
            description,
            amount * 100,
            category,
            (today - timedelta(days=days_ago)).isoformat(),
            created_at,
            "demo",
        )
        for days_ago, description, amount, category in DEMO_ROWS
    ]
