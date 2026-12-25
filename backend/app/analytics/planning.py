"""Plan vs Reality: monthly plans the user sets, compared with recorded spending."""

from __future__ import annotations

from datetime import date

from .calculations import MONTHS, in_range, rupees, total_paise

NEAR_THRESHOLD = 0.8
_STATUS_RANK = {"over": 0, "near": 1, "on_track": 2}


def month_label(day: date) -> str:
    return f"{MONTHS[day.month - 1]} {day.year}"


def build_plan_vs_reality(rows, today: date, budgets) -> dict:
    """`budgets` is a list of rows/dicts with `category` and `amount_paise`.

    Reality is the calendar month so far (1st of the month through today).
    """
    start = today.replace(day=1)
    end = today
    month_rows = in_range(rows, start, end)

    planned_categories: set[str] = set()
    items: list[dict] = []
    for budget in budgets:
        category = budget["category"]
        planned = int(budget["amount_paise"])
        planned_categories.add(category)
        matching = [r for r in month_rows if r["category"] == category]
        spent = total_paise(matching)
        if spent > planned:
            status = "over"
        elif planned > 0 and spent >= planned * NEAR_THRESHOLD:
            status = "near"
        else:
            status = "on_track"
        items.append(
            {
                "category": category,
                "planned": rupees(planned),
                "spent": rupees(spent),
                "remaining": rupees(planned - spent),
                "share": round(spent / planned, 4),
                "status": status,
                "record_count": len(matching),
                "_planned_paise": planned,
                "_spent_paise": spent,
            }
        )

    items.sort(key=lambda item: (_STATUS_RANK[item["status"]], -item["share"], item["category"]))

    unplanned = []
    for category in sorted({r["category"] for r in month_rows} - planned_categories):
        spent = total_paise([r for r in month_rows if r["category"] == category])
        unplanned.append({"category": category, "spent": rupees(spent)})
    unplanned.sort(key=lambda item: (-item["spent"], item["category"]))

    total_planned = sum(item.pop("_planned_paise") for item in items)
    total_spent = sum(item.pop("_spent_paise") for item in items)

    return {
        "month": start.strftime("%Y-%m"),
        "month_label": month_label(today),
        "start": start.isoformat(),
        "end": end.isoformat(),
        "total_planned": rupees(total_planned),
        "total_spent": rupees(total_spent),
        "items": items,
        "unplanned": unplanned,
    }
