"""Money Mirror insight builder (Phase 4: analytics-backed observations).

Every insight is built from calculated numbers and carries the transaction
records that support it. Language is plain and supportive, never judgemental.
The template text lives here in Python - no language model invents a figure.
"""

from __future__ import annotations

from datetime import date

from ..schemas.transaction import row_to_out
from .calculations import (
    MONTHS,
    category_changes,
    category_totals,
    find_recurring,
    format_inr,
    in_range,
    month_window,
    total_paise,
    week_totals,
    week_window,
    zero_spend_days,
)

MAX_EVIDENCE = 30


def _evidence(rows_by_id: dict, ids: list[int], limit: int = MAX_EVIDENCE) -> list:
    chosen = ids[:limit]
    return [row_to_out(rows_by_id[i]) for i in chosen if i in rows_by_id]


def _public_week(week: dict) -> dict:
    return {k: v for k, v in week.items() if not k.startswith("_")}


def build_insights(rows, today: date) -> dict:
    week = week_totals(rows, today)
    rows_by_id = {row["id"]: row for row in rows}
    insights: list[dict] = []

    if not rows:
        return {
            "as_of": today.isoformat(),
            "week": _public_week(week),
            "limited_data": True,
            "transaction_count": 0,
            "insights": [
                {
                    "id": "empty",
                    "type": "empty",
                    "title": "Nothing to reflect on yet",
                    "detail": (
                        "Once you record a few expenses, this page will show your "
                        "repeating expenses, the biggest change from last week and "
                        "one positive observation."
                    ),
                    "why_it_matters": "Insights need records to stand on. Two or three entries are enough to start.",
                    "evidence_transaction_ids": [],
                    "evidence": [],
                    "metric": {},
                }
            ],
        }

    # ---- A. Spending blind spots: repeated small expenses (this month) ---- #
    month_start, month_end = month_window(today)
    month_rows = in_range(rows, month_start, month_end)
    recurring = find_recurring(month_rows)
    month_name = MONTHS[today.month - 1]

    for item in recurring[:2]:
        insights.append(
            {
                "id": f"recurring:{item['label'].lower()}",
                "type": "recurring",
                "title": f"“{item['label']}” keeps coming back",
                "detail": (
                    f"You recorded {item['label']} on {item['days']} different days in "
                    f"{month_name} — {item['count']} times in total, adding up to "
                    f"{format_inr(round(item['amount'] * 100))}."
                ),
                "why_it_matters": (
                    "Small repeated expenses are the easiest to overlook because no "
                    "single one feels big. This total is what you actually spent."
                ),
                "evidence_transaction_ids": item["ids"][:MAX_EVIDENCE],
                "evidence": _evidence(rows_by_id, item["ids"]),
                "metric": {
                    "label": item["label"],
                    "days": item["days"],
                    "count": item["count"],
                    "total": item["amount"],
                    "category": item["category"],
                },
            }
        )

    # ---- B. Behaviour pattern: what changed vs last week ---- #
    changes = category_changes(rows, today)
    increased = [c for c in changes if c["delta_paise"] > 0 and c["prev_paise"] > 0]
    new_spend = [c for c in changes if c["prev_paise"] == 0 and c["this_paise"] > 0]
    decreased = [c for c in changes if c["delta_paise"] < 0]

    if increased:
        top = increased[0]
        pct = round(top["delta_paise"] / top["prev_paise"] * 100)
        insights.append(
            {
                "id": f"change:{top['category'].lower()}",
                "type": "change",
                "title": f"{top['category']} spending is up {format_inr(top['delta_paise'])}",
                "detail": (
                    f"You recorded {format_inr(top['this_paise'])} on {top['category']} in "
                    f"the last 7 days, against {format_inr(top['prev_paise'])} the week "
                    f"before — about {pct}% more."
                ),
                "why_it_matters": (
                    "One category moving this much is usually where the week's money "
                    "went. The transactions below show exactly what changed."
                ),
                "evidence_transaction_ids": top["ids"][:MAX_EVIDENCE],
                "evidence": _evidence(rows_by_id, top["ids"]),
                "metric": {
                    "category": top["category"],
                    "this_week": top["this_amount"],
                    "last_week": top["prev_amount"],
                    "delta": top["delta"],
                    "change_pct": pct,
                },
            }
        )
    elif new_spend:
        top = new_spend[0]
        insights.append(
            {
                "id": f"change:{top['category'].lower()}",
                "type": "change",
                "title": f"New spending in {top['category']} this week",
                "detail": (
                    f"You recorded {format_inr(top['this_paise'])} on {top['category']} in "
                    "the last 7 days. There was nothing in this category the week before."
                ),
                "why_it_matters": (
                    "A brand-new expense is worth noticing early, before it becomes a habit."
                ),
                "evidence_transaction_ids": top["ids"][:MAX_EVIDENCE],
                "evidence": _evidence(rows_by_id, top["ids"]),
                "metric": {
                    "category": top["category"],
                    "this_week": top["this_amount"],
                    "last_week": 0,
                    "delta": top["delta"],
                },
            }
        )

    # ---- C. Positive observation ---- #
    if decreased:
        top = decreased[0]
        if top["this_paise"] == 0:
            insights.append(
                {
                    "id": f"positive:{top['category'].lower()}",
                    "type": "positive",
                    "title": f"No {top['category']} spending this week",
                    "detail": (
                        f"You recorded nothing on {top['category']} in the last 7 days, against "
                        f"{format_inr(top['prev_paise'])} the week before."
                    ),
                    "why_it_matters": "A change for the better is worth noticing — it shows what worked.",
                    "evidence_transaction_ids": [],
                    "evidence": [],
                    "metric": {
                        "category": top["category"],
                        "this_week": 0,
                        "last_week": top["prev_amount"],
                        "delta": top["delta"],
                    },
                }
            )
        else:
            insights.append(
                {
                    "id": f"positive:{top['category'].lower()}",
                    "type": "positive",
                    "title": f"{top['category']} spending is down {format_inr(-top['delta_paise'])}",
                    "detail": (
                        f"You recorded {format_inr(top['this_paise'])} on {top['category']} this "
                        f"week, down from {format_inr(top['prev_paise'])} last week."
                    ),
                    "why_it_matters": "A change for the better is worth noticing — it shows what worked.",
                    "evidence_transaction_ids": top["ids"][:MAX_EVIDENCE],
                    "evidence": _evidence(rows_by_id, top["ids"]),
                    "metric": {
                        "category": top["category"],
                        "this_week": top["this_amount"],
                        "last_week": top["prev_amount"],
                        "delta": top["delta"],
                    },
                }
            )
    else:
        quiet_days = zero_spend_days(rows, today)
        w = week_window(today)
        this_week_rows = in_range(rows, w["this_start"], w["this_end"])
        this_categories = category_totals(this_week_rows)
        if quiet_days >= 2:
            insights.append(
                {
                    "id": "positive:quiet-days",
                    "type": "positive",
                    "title": f"No-spend days this week: {quiet_days}",
                    "detail": (
                        f"You recorded no spending on {quiet_days} of the last 7 days. "
                        "Those days count too."
                    ),
                    "why_it_matters": "A weekly total is shaped by the days you didn't spend as much as the ones you did.",
                    "evidence_transaction_ids": [],
                    "evidence": [],
                    "metric": {"zero_spend_days": quiet_days},
                }
            )
        elif len(this_categories) >= 3:
            insights.append(
                {
                    "id": "positive:spread",
                    "type": "positive",
                    "title": f"Your week is spread across {len(this_categories)} categories",
                    "detail": (
                        "No single category dominates your last 7 days of recorded spending — "
                        f"your biggest is {this_categories[0]['category']} at "
                        f"{round(this_categories[0]['share'] * 100)}%."
                    ),
                    "why_it_matters": "Balanced spending leaves room to adjust if something changes.",
                    "evidence_transaction_ids": [r["id"] for r in this_week_rows][:MAX_EVIDENCE],
                    "evidence": _evidence(rows_by_id, [r["id"] for r in this_week_rows]),
                    "metric": {"categories": len(this_categories)},
                }
            )
        elif this_week_rows:
            this_total = total_paise(this_week_rows)
            insights.append(
                {
                    "id": "positive:recorded",
                    "type": "positive",
                    "title": "Your week is on record",
                    "detail": (
                        f"You have recorded {format_inr(this_total)} across "
                        f"{len(this_week_rows)} transactions in the last 7 days."
                    ),
                    "why_it_matters": "Recorded spending is the only spending you can actually reflect on.",
                    "evidence_transaction_ids": [r["id"] for r in this_week_rows][:MAX_EVIDENCE],
                    "evidence": _evidence(rows_by_id, [r["id"] for r in this_week_rows]),
                    "metric": {"this_week": round(this_total / 100, 2), "count": len(this_week_rows)},
                }
            )

    return {
        "as_of": today.isoformat(),
        "week": _public_week(week),
        "limited_data": len(rows) < 3,
        "transaction_count": len(rows),
        "insights": insights,
    }
