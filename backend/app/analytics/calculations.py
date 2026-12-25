"""Pure calculation helpers for spending analytics.

Every function here takes plain rows (sqlite3.Row or dict) with the columns of
the ``transactions`` table and returns plain dicts. No database access, no AI.
All money is handled in integer paise and only converted to rupees at the edge.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


# --------------------------------------------------------------------------- #
# Formatting
# --------------------------------------------------------------------------- #

def format_inr(paise: int) -> str:
    """Format paise as Indian rupees with Indian digit grouping: ₹1,23,456."""
    rupees, paise_part = divmod(int(paise), 100)
    digits = str(rupees)
    if len(digits) > 3:
        last3, rest = digits[-3:], digits[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        grouped = ",".join(groups + [last3])
    else:
        grouped = digits
    return f"₹{grouped}" + (f".{paise_part:02d}" if paise_part else "")


def rupees(paise: int) -> float:
    return round(paise / 100, 2)


# --------------------------------------------------------------------------- #
# Date windows
# --------------------------------------------------------------------------- #

def week_window(today: date) -> dict:
    """The current week is the last 7 days ending today; the previous week is
    the 7 days before that. Simple, unambiguous, and always full of data."""
    return {
        "this_start": today - timedelta(days=6),
        "this_end": today,
        "prev_start": today - timedelta(days=13),
        "prev_end": today - timedelta(days=7),
    }


def month_window(today: date) -> tuple[date, date]:
    return today.replace(day=1), today


def in_range(rows, start: date | None, end: date | None):
    out = []
    for row in rows:
        day = date.fromisoformat(row["occurred_on"])
        if start is not None and day < start:
            continue
        if end is not None and day > end:
            continue
        out.append(row)
    return out


# --------------------------------------------------------------------------- #
# Totals
# --------------------------------------------------------------------------- #

def total_paise(rows) -> int:
    return sum(int(row["amount_paise"]) for row in rows)


def category_totals(rows) -> list[dict]:
    """Category split, largest first, with share of total (0..1)."""
    buckets: dict[str, dict] = defaultdict(lambda: {"amount_paise": 0, "count": 0})
    for row in rows:
        bucket = buckets[row["category"]]
        bucket["amount_paise"] += int(row["amount_paise"])
        bucket["count"] += 1
    total = total_paise(rows) or 1
    out = [
        {
            "category": name,
            "amount": rupees(bucket["amount_paise"]),
            "count": bucket["count"],
            "share": round(bucket["amount_paise"] / total, 4),
        }
        for name, bucket in buckets.items()
    ]
    out.sort(key=lambda item: (-item["amount"], item["category"]))
    return out


def daily_totals(rows, start: date, end: date) -> list[dict]:
    """One entry per day from start to end (inclusive), zero-filled."""
    by_day: dict[str, int] = defaultdict(int)
    for row in rows:
        by_day[row["occurred_on"]] += int(row["amount_paise"])
    out = []
    day = start
    while day <= end:
        key = day.isoformat()
        out.append({"date": key, "amount": rupees(by_day.get(key, 0))})
        day += timedelta(days=1)
    return out


def week_totals(rows, today: date) -> dict:
    """This week vs previous week totals, plus percentage change."""
    w = week_window(today)
    this_week = total_paise(in_range(rows, w["this_start"], w["this_end"]))
    prev_week = total_paise(in_range(rows, w["prev_start"], w["prev_end"]))
    change_pct = None
    if prev_week > 0:
        change_pct = round((this_week - prev_week) / prev_week * 100, 1)
    return {
        "start": w["this_start"].isoformat(),
        "end": w["this_end"].isoformat(),
        "total": rupees(this_week),
        "previous_total": rupees(prev_week),
        "change_pct": change_pct,
        "_this_paise": this_week,
        "_prev_paise": prev_week,
    }


# --------------------------------------------------------------------------- #
# Pattern detection
# --------------------------------------------------------------------------- #

def find_recurring(rows, min_days: int = 3, min_total_paise: int = 10_000) -> list[dict]:
    """Repeated expenses: the same description recorded on >= min_days distinct
    days (and worth at least ₹100 in total, so ₹5 repeats don't shout)."""
    groups: dict[str, dict] = {}
    for row in rows:
        key = " ".join(row["description"].lower().split())
        group = groups.setdefault(
            key,
            {
                "label": " ".join(row["description"].split()),
                "category": row["category"],
                "amount_paise": 0,
                "count": 0,
                "days": set(),
                "ids": [],
            },
        )
        group["amount_paise"] += int(row["amount_paise"])
        group["count"] += 1
        group["days"].add(row["occurred_on"])
        group["ids"].append(row["id"])

    out = []
    for group in groups.values():
        if len(group["days"]) >= min_days and group["amount_paise"] >= min_total_paise:
            out.append(
                {
                    "label": group["label"],
                    "category": group["category"],
                    "days": len(group["days"]),
                    "count": group["count"],
                    "amount": rupees(group["amount_paise"]),
                    "_amount_paise": group["amount_paise"],
                    "ids": sorted(group["ids"]),
                }
            )
    out.sort(key=lambda item: (-item["_amount_paise"], item["label"]))
    return out


def category_changes(rows, today: date) -> list[dict]:
    """Per-category change between this week and last week, biggest absolute
    change first. Only categories with any recorded amount in either week."""
    w = week_window(today)
    this_rows = in_range(rows, w["this_start"], w["this_end"])
    prev_rows = in_range(rows, w["prev_start"], w["prev_end"])

    this_by = {c["category"]: c for c in category_totals(this_rows)}
    prev_by = {c["category"]: c for c in category_totals(prev_rows)}

    out = []
    for name in set(this_by) | set(prev_by):
        this_amt = round((this_by.get(name, {}).get("amount", 0)) * 100)
        prev_amt = round((prev_by.get(name, {}).get("amount", 0)) * 100)
        delta = this_amt - prev_amt
        out.append(
            {
                "category": name,
                "this_paise": this_amt,
                "prev_paise": prev_amt,
                "delta_paise": delta,
                "this_amount": rupees(this_amt),
                "prev_amount": rupees(prev_amt),
                "delta": rupees(delta),
                "ids": [r["id"] for r in this_rows if r["category"] == name],
            }
        )
    out.sort(key=lambda item: (-abs(item["delta_paise"]), item["category"]))
    return out


def zero_spend_days(rows, today: date, days: int = 7) -> int:
    start = today - timedelta(days=days - 1)
    spent_days = {row["occurred_on"] for row in in_range(rows, start, today)}
    return days - len(spent_days)
