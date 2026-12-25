"""Weekly Money Mirror: a personal weekly reflection built from the numbers.

Sections: most frequent category, biggest change vs last week, repeated
expenses worth reviewing, a positive observation and one practical opportunity.
All text is built from calculated figures in Python.
"""

from __future__ import annotations

import calendar
from datetime import date

from ..schemas.transaction import row_to_out
from .calculations import (
    category_totals,
    format_inr,
    in_range,
    week_window,
)
from .insights import build_insights
from .planning import build_plan_vs_reality

MAX_EVIDENCE = 30


def _most_frequent(rows, today: date, rows_by_id: dict) -> dict | None:
    window = week_window(today)
    week_rows = in_range(rows, window["this_start"], window["this_end"])
    if not week_rows:
        return None
    totals = category_totals(week_rows)
    # Most records first; ties go to the category with more money.
    top = sorted(totals, key=lambda c: (-c["count"], -c["amount"], c["category"]))[0]
    ids = [r["id"] for r in week_rows if r["category"] == top["category"]][:MAX_EVIDENCE]
    return {
        "category": top["category"],
        "count": top["count"],
        "amount": top["amount"],
        "share": top["share"],
        "evidence_transaction_ids": ids,
        "evidence": [row_to_out(rows_by_id[i]) for i in ids],
    }


def _opportunity(rows, today: date, budgets, repeated: list[dict], most_frequent: dict | None) -> dict:
    plan = build_plan_vs_reality(rows, today, budgets)
    over = [item for item in plan["items"] if item["status"] == "over"]
    days_in_month = calendar.monthrange(today.year, today.month)[1]
    days_left = days_in_month - today.day

    # 1. A plan that is already over is the most concrete thing to fix.
    if over:
        top = max(over, key=lambda item: item["spent"] - item["planned"])
        over_paise = round((top["spent"] - top["planned"]) * 100)
        return {
            "title": f"You are {format_inr(over_paise)} over your {top['category']} plan",
            "detail": (
                f"You planned {format_inr(round(top['planned'] * 100))} for {top['category']} "
                f"this month and have recorded {format_inr(round(top['spent'] * 100))}. "
                f"{days_left} days are left in {plan['month_label']}."
            ),
            "action": "plan",
            "metric": {"category": top["category"], "over": round(over_paise / 100, 2)},
        }

    # 2. A repeated expense with a small weekly limit suggested.
    if repeated:
        top = repeated[0]
        label = top["metric"].get("label") or top["metric"].get("category", "this expense")
        total_paise = round(top["metric"]["total"] * 100)
        days_elapsed = max(today.day, 1)
        weekly = round(total_paise * 7 / days_elapsed)
        trim = round(weekly * 0.2)
        if trim >= 500:  # at least ₹5 a week to be worth suggesting
            return {
                "title": f"Try a small weekly limit on {label}",
                "detail": (
                    f"You have recorded {label} on {top['metric']['days']} days this month "
                    f"({format_inr(total_paise)}), about {format_inr(weekly)} a week so far. "
                    f"A limit 20% lower would be {format_inr(trim)} less each week — test it in "
                    "the What-If simulator."
                ),
                "action": "whatif",
                "metric": {
                    "label": label,
                    "weekly_average": round(weekly / 100, 2),
                    "weekly_trim": round(trim / 100, 2),
                    "total": top["metric"]["total"],
                },
            }

    # 3. One category taking a big share of the week.
    if most_frequent and most_frequent["share"] >= 0.4:
        pct = round(most_frequent["share"] * 100)
        return {
            "title": f"{most_frequent['category']} is {pct}% of this week",
            "detail": (
                f"You recorded {most_frequent['count']} {most_frequent['category']} expenses this "
                f"week ({format_inr(round(most_frequent['amount'] * 100))}). Setting a monthly "
                "plan for it would make next week's comparison concrete."
            ),
            "action": "plan",
            "metric": {"category": most_frequent["category"], "share": most_frequent["share"]},
        }

    # 4. Nothing to work with yet.
    if rows:
        return {
            "title": "Set a plan for your biggest category",
            "detail": (
                "You have not set a monthly plan yet. Pick your biggest category and compare "
                "plan with reality as the month goes on."
            ),
            "action": "plan",
            "metric": {},
        }

    return {
        "title": "Nothing to reflect on yet",
        "detail": "Record two or three expenses and your weekly reflection starts taking shape.",
        "action": None,
        "metric": {},
    }


def build_reflection(rows, today: date, budgets) -> dict:
    base = build_insights(rows, today)
    insights = base["insights"]
    rows_by_id = {row["id"]: row for row in rows}

    repeated = [i for i in insights if i["type"] == "recurring"]
    biggest_change = next((i for i in insights if i["type"] == "change"), None)
    positive = next((i for i in insights if i["type"] == "positive"), None)
    most_frequent = _most_frequent(rows, today, rows_by_id)
    opportunity = _opportunity(rows, today, budgets, repeated, most_frequent)

    return {
        "as_of": today.isoformat(),
        "week": base["week"],
        "limited_data": base["limited_data"],
        "transaction_count": base["transaction_count"],
        "most_frequent": most_frequent,
        "biggest_change": biggest_change,
        "repeated": repeated,
        "positive": positive,
        "opportunity": opportunity,
    }
