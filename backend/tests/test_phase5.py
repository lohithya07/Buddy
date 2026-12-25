"""Phase 5 tests: savings goals, plan vs reality, what-if simulator, weekly reflection."""

from __future__ import annotations

from datetime import timedelta

import pytest

from app.config import today_local

TODAY = today_local()


def iso(days_ago: int = 0) -> str:
    return (TODAY - timedelta(days=days_ago)).isoformat()


def add(client, description, amount, category, days_ago=0):
    response = client.post(
        "/api/transactions",
        json={
            "description": description,
            "amount": amount,
            "category": category,
            "occurred_on": iso(days_ago),
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def month_start() -> str:
    return TODAY.replace(day=1).isoformat()


# --------------------------------------------------------------------------- #
# Savings goals
# --------------------------------------------------------------------------- #

def test_goal_create_defaults(client):
    response = client.post("/api/goals", json={"name": "  New phone  ", "target": 2000})
    assert response.status_code == 201
    goal = response.json()
    assert goal["name"] == "New phone"
    assert goal["target"] == 2000.0
    assert goal["saved"] == 0.0
    assert goal["remaining"] == 2000.0
    assert goal["progress_pct"] == 0
    assert goal["achieved"] is False
    assert goal["target_date"] is None


def test_goal_contribute_and_achieve(client):
    goal = client.post("/api/goals", json={"name": "Trip", "target": 2000}).json()

    step = client.post(f"/api/goals/{goal['id']}/contribute", json={"amount": 500}).json()
    assert step["saved"] == 500.0
    assert step["remaining"] == 1500.0
    assert step["progress_pct"] == 25
    assert step["achieved"] is False

    done = client.post(f"/api/goals/{goal['id']}/contribute", json={"amount": 1600}).json()
    assert done["saved"] == 2100.0
    assert done["remaining"] == 0.0
    assert done["progress_pct"] == 100
    assert done["achieved"] is True


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "target": 100},
        {"name": "Trip", "target": 0},
        {"name": "Trip", "target": -5},
        {"name": "Trip", "target": 100, "target_date": (TODAY - timedelta(days=1)).isoformat()},
        {"name": "Trip"},
    ],
)
def test_goal_create_validation(client, payload):
    assert client.post("/api/goals", json=payload).status_code == 422


def test_goal_contribute_validation(client):
    goal = client.post("/api/goals", json={"name": "Trip", "target": 2000}).json()
    assert client.post(f"/api/goals/{goal['id']}/contribute", json={"amount": 0}).status_code == 422
    assert client.post(f"/api/goals/{goal['id']}/contribute", json={"amount": -10}).status_code == 422
    assert client.post("/api/goals/99999/contribute", json={"amount": 10}).status_code == 404


def test_goal_patch_and_delete(client):
    goal = client.post("/api/goals", json={"name": "Trip", "target": 2000}).json()
    future = (TODAY + timedelta(days=30)).isoformat()

    updated = client.patch(
        f"/api/goals/{goal['id']}", json={"name": "Goa trip", "target": 3000, "target_date": future}
    ).json()
    assert updated["name"] == "Goa trip"
    assert updated["target"] == 3000.0
    assert updated["target_date"] == future

    cleared = client.patch(f"/api/goals/{goal['id']}", json={"target_date": None}).json()
    assert cleared["target_date"] is None

    past = client.patch(
        f"/api/goals/{goal['id']}", json={"target_date": (TODAY - timedelta(days=1)).isoformat()}
    )
    assert past.status_code == 422

    assert client.delete(f"/api/goals/{goal['id']}").json() == {"deleted": 1}
    assert client.delete(f"/api/goals/{goal['id']}").status_code == 404
    assert client.get("/api/goals").json() == []


def test_goal_list_puts_achieved_last(client):
    first = client.post("/api/goals", json={"name": "Laptop", "target": 1000}).json()
    client.post(f"/api/goals/{first['id']}/contribute", json={"amount": 1000})
    client.post("/api/goals", json={"name": "Trip", "target": 2000})
    names = [g["name"] for g in client.get("/api/goals").json()]
    assert names == ["Trip", "Laptop"]


# --------------------------------------------------------------------------- #
# Plan vs Reality
# --------------------------------------------------------------------------- #

def test_plan_vs_reality_empty(client):
    body = client.get("/api/budgets").json()
    assert body["items"] == []
    assert body["unplanned"] == []
    assert body["total_planned"] == 0
    assert body["month"] == TODAY.strftime("%Y-%m")


def test_plan_vs_reality_compares_plan_with_month_spend(client):
    add(client, "Bus fare", 420, "Transport", days_ago=0)
    response = client.put("/api/budgets/Transport", json={"amount": 500})
    assert response.status_code == 200
    item = response.json()
    assert item["category"] == "Transport"
    assert item["planned"] == 500.0
    assert item["spent"] == 420.0
    assert item["remaining"] == 80.0
    assert item["share"] == pytest.approx(0.84, abs=0.001)
    assert item["status"] == "near"
    assert item["record_count"] == 1

    body = client.get("/api/budgets").json()
    assert body["total_planned"] == 500.0
    assert body["total_spent"] == 420.0
    assert [i["category"] for i in body["items"]] == ["Transport"]


def test_plan_status_and_unplanned_categories(client):
    add(client, "Lunch", 300, "Food", days_ago=0)
    add(client, "Shirt", 600, "Shopping", days_ago=0)
    add(client, "Snacks", 50, "Food", days_ago=0)

    client.put("/api/budgets/Food", json={"amount": 1000})  # 350/1000 -> on track
    client.put("/api/budgets/Shopping", json={"amount": 500})  # 600/500 -> over

    body = client.get("/api/budgets").json()
    by_cat = {i["category"]: i for i in body["items"]}
    assert by_cat["Food"]["status"] == "on_track"
    assert by_cat["Food"]["spent"] == 350.0
    assert by_cat["Shopping"]["status"] == "over"
    assert by_cat["Shopping"]["remaining"] == -100.0
    # over-plan categories come first
    assert body["items"][0]["category"] == "Shopping"
    assert body["total_planned"] == 1500.0
    assert body["total_spent"] == 950.0
    assert body["unplanned"] == []


def test_plan_upsert_and_delete(client):
    client.put("/api/budgets/Food", json={"amount": 1000})
    item = client.put("/api/budgets/food", json={"amount": 750}).json()  # case-insensitive
    assert item["category"] == "Food"
    assert item["planned"] == 750.0
    assert len(client.get("/api/budgets").json()["items"]) == 1

    assert client.delete("/api/budgets/Food").json() == {"deleted": 1}
    assert client.delete("/api/budgets/Food").status_code == 404


def test_plan_validation(client):
    assert client.put("/api/budgets/Travel", json={"amount": 500}).status_code == 422
    assert client.put("/api/budgets/Food", json={"amount": 0}).status_code == 422
    assert client.put("/api/budgets/Food", json={"amount": -10}).status_code == 422


def test_plan_counts_only_this_month(client):
    # a record in the previous month must not count towards this month's plan
    previous_month_day = TODAY.replace(day=1) - timedelta(days=1)
    client.post(
        "/api/transactions",
        json={
            "description": "Old lunch",
            "amount": 900,
            "category": "Food",
            "occurred_on": previous_month_day.isoformat(),
        },
    )
    add(client, "Lunch", 100, "Food", days_ago=0)
    item = client.put("/api/budgets/Food", json={"amount": 500}).json()
    assert item["spent"] == 100.0
    assert item["record_count"] == 1


def test_unplanned_lists_spending_without_a_plan(client):
    add(client, "Lunch", 200, "Food", days_ago=0)
    add(client, "Bus", 50, "Transport", days_ago=0)
    client.put("/api/budgets/Food", json={"amount": 500})
    body = client.get("/api/budgets").json()
    assert body["unplanned"] == [{"category": "Transport", "spent": 50.0}]


# --------------------------------------------------------------------------- #
# What-If simulator
# --------------------------------------------------------------------------- #

def test_whatif_with_no_data(client):
    body = client.post(
        "/api/analytics/whatif", json={"category": "all", "change_per_week": -50, "weeks": 4}
    ).json()
    assert body["baseline_weekly"] == 0.0
    assert body["projected_weekly"] == 0.0
    assert body["projected_total"] == 0.0
    assert body["difference"] == 0.0
    assert body["capped"] is True
    assert "not a prediction" in body["disclaimer"]


def test_whatif_calculation_over_four_weeks(client):
    # ₹200 over 4 days -> ₹350 a week
    add(client, "Lunch", 100, "Food", days_ago=0)
    add(client, "Lunch", 100, "Food", days_ago=3)

    body = client.post(
        "/api/analytics/whatif", json={"category": "Food", "change_per_week": -50, "weeks": 4}
    ).json()
    assert body["baseline_weekly"] == 350.0
    assert body["baseline_total"] == 1400.0
    assert body["projected_weekly"] == 300.0
    assert body["projected_total"] == 1200.0
    assert body["difference"] == -200.0
    assert body["capped"] is False
    assert body["basis"]["total"] == 200.0
    assert body["basis"]["days"] == 4


def test_whatif_can_also_model_spending_more(client):
    add(client, "Lunch", 100, "Food", days_ago=0)
    add(client, "Lunch", 100, "Food", days_ago=3)
    body = client.post(
        "/api/analytics/whatif", json={"category": "Food", "change_per_week": 100, "weeks": 2}
    ).json()
    assert body["projected_weekly"] == 450.0
    assert body["difference"] == 200.0


def test_whatif_category_filter(client):
    add(client, "Lunch", 100, "Food", days_ago=0)
    add(client, "Lunch", 100, "Food", days_ago=3)
    add(client, "Bus", 500, "Transport", days_ago=0)

    food = client.post(
        "/api/analytics/whatif", json={"category": "food", "change_per_week": -50, "weeks": 4}
    ).json()
    assert food["category"] == "Food"
    assert food["baseline_weekly"] == 350.0  # Transport is excluded

    transport = client.post(
        "/api/analytics/whatif", json={"category": "Transport", "change_per_week": -50, "weeks": 4}
    ).json()
    assert transport["baseline_weekly"] == 875.0  # ₹500 over 4 days


def test_whatif_never_goes_below_zero(client):
    add(client, "Lunch", 100, "Food", days_ago=0)
    add(client, "Lunch", 100, "Food", days_ago=3)
    body = client.post(
        "/api/analytics/whatif", json={"category": "Food", "change_per_week": -1000, "weeks": 4}
    ).json()
    assert body["capped"] is True
    assert body["projected_weekly"] == 0.0
    assert body["projected_total"] == 0.0
    assert body["difference"] == -1400.0


@pytest.mark.parametrize(
    "payload",
    [
        {"category": "Travel", "change_per_week": -50, "weeks": 4},
        {"category": "all", "change_per_week": -50, "weeks": 0},
        {"category": "all", "change_per_week": -50, "weeks": 53},
        {"category": "all", "change_per_week": -2000000, "weeks": 4},
        {"category": "all", "weeks": 4},
    ],
)
def test_whatif_validation(client, payload):
    assert client.post("/api/analytics/whatif", json=payload).status_code == 422


# --------------------------------------------------------------------------- #
# Weekly reflection
# --------------------------------------------------------------------------- #

def test_reflection_empty(client):
    body = client.get("/api/analytics/reflection").json()
    assert body["limited_data"] is True
    assert body["transaction_count"] == 0
    assert body["most_frequent"] is None
    assert body["biggest_change"] is None
    assert body["repeated"] == []
    assert body["positive"] is None
    assert body["opportunity"]["action"] is None
    assert "Nothing to reflect on yet" in body["opportunity"]["title"]


def test_reflection_sections(client):
    add(client, "Lunch", 60, "Food", days_ago=0)
    add(client, "Snacks", 40, "Food", days_ago=0)
    add(client, "Bus fare", 30, "Transport", days_ago=0)
    add(client, "Lunch", 50, "Food", days_ago=1)
    add(client, "Lunch", 100, "Food", days_ago=8)

    body = client.get("/api/analytics/reflection").json()
    assert body["limited_data"] is False

    frequent = body["most_frequent"]
    assert frequent["category"] == "Food"
    assert frequent["count"] == 3
    assert frequent["amount"] == 150.0
    assert len(frequent["evidence"]) == 3
    assert frequent["share"] == pytest.approx(150 / 180, abs=0.01)

    assert body["biggest_change"]["type"] == "change"
    assert body["biggest_change"]["metric"]["category"] == "Food"
    assert body["biggest_change"]["metric"]["delta"] == 50.0

    assert body["positive"]["type"] == "positive"
    assert body["opportunity"]["title"]
    assert body["opportunity"]["action"] in {"whatif", "plan"}


def test_reflection_opportunity_when_a_plan_is_over(client):
    add(client, "Lunch", 600, "Food", days_ago=0)
    client.put("/api/budgets/Food", json={"amount": 500})

    body = client.get("/api/analytics/reflection").json()
    opportunity = body["opportunity"]
    assert "over your Food plan" in opportunity["title"]
    assert "₹100" in opportunity["title"]
    assert opportunity["action"] == "plan"
    assert opportunity["metric"]["over"] == 100.0


def test_reflection_opportunity_points_to_whatif_for_repeats(client):
    if TODAY.day < 4:
        pytest.skip("needs at least 4 days in the current month")
    for days_ago in range(3):
        add(client, "Snacks", 45, "Food", days_ago=days_ago)

    body = client.get("/api/analytics/reflection").json()
    assert body["repeated"], body
    opportunity = body["opportunity"]
    assert opportunity["action"] == "whatif"
    assert "Snacks" in opportunity["title"]
    assert opportunity["metric"]["weekly_trim"] > 0


def test_reflection_opportunity_plan_share_fallback(client):
    # No plan, no repeats: a dominant category suggests setting a plan
    add(client, "Lunch", 100, "Food", days_ago=0)
    add(client, "Bus fare", 20, "Transport", days_ago=0)
    body = client.get("/api/analytics/reflection").json()
    assert body["opportunity"]["action"] == "plan"
    assert "Food" in body["opportunity"]["title"]
