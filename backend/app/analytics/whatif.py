"""What-If simulator: arithmetic on a hypothetical weekly change in spending.

This is a simple calculation, not a forecast. The response always carries a
disclaimer, and the UI labels every number as hypothetical.
"""

from __future__ import annotations

from datetime import date, timedelta

from .calculations import in_range, rupees, total_paise

BASIS_DAYS = 28  # look back up to four weeks for the baseline

DISCLAIMER = (
    "This is a hypothetical calculation, not a prediction or a guaranteed saving. "
    "It assumes your future spending looks like your recent weeks, plus the change you chose."
)


def simulate(rows, today: date, category: str, change_per_week: float, weeks: int) -> dict:
    """`category` is "all" or a canonical category name; `change_per_week` is in
    rupees and negative means spending less."""
    if rows:
        first_day = min(date.fromisoformat(r["occurred_on"]) for r in rows)
    else:
        first_day = today

    window_start = max(today - timedelta(days=BASIS_DAYS - 1), first_day)
    span_days = (today - window_start).days + 1
    span_weeks = span_days / 7

    window_rows = in_range(rows, window_start, today)
    if category != "all":
        window_rows = [r for r in window_rows if r["category"] == category]
    window_total = total_paise(window_rows)

    baseline_weekly = round(window_total / span_weeks) if span_weeks > 0 else 0
    change_paise = round(float(change_per_week) * 100)
    projected_weekly = baseline_weekly + change_paise
    capped = projected_weekly < 0
    if capped:
        projected_weekly = 0

    baseline_total = baseline_weekly * weeks
    projected_total = projected_weekly * weeks

    return {
        "category": category,
        "weeks": weeks,
        "change_per_week": rupees(change_paise),
        "baseline_weekly": rupees(baseline_weekly),
        "baseline_total": rupees(baseline_total),
        "projected_weekly": rupees(projected_weekly),
        "projected_total": rupees(projected_total),
        "difference": rupees(projected_total - baseline_total),
        "capped": capped,
        "basis": {
            "start": window_start.isoformat(),
            "end": today.isoformat(),
            "days": span_days,
            "weeks": round(span_weeks, 2),
            "total": rupees(window_total),
        },
        "disclaimer": DISCLAIMER,
    }
