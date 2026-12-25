"""End-to-end API tests against the real FastAPI app and a temporary SQLite file."""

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


# --------------------------------------------------------------------------- #
# Health and categories
# --------------------------------------------------------------------------- #

def test_health_reports_local_mode_without_key(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["ai"]["configured"] is False
    assert body["ai"]["mode"] == "local-rules"


def test_default_categories(client):
    names = [c["name"] for c in client.get("/api/categories").json()]
    assert names == [
        "Food", "Transport", "Education", "Shopping",
        "Entertainment", "Healthcare", "Bills", "Other",
    ]


# --------------------------------------------------------------------------- #
# Create / validate
# --------------------------------------------------------------------------- #

def test_create_transaction_defaults_to_today(client):
    response = client.post(
        "/api/transactions",
        json={"description": "  Lunch   in canteen ", "amount": 90, "category": "food"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["description"] == "Lunch in canteen"
    assert body["amount"] == 90.0
    assert body["category"] == "Food"  # case-normalised to the canonical name
    assert body["occurred_on"] == TODAY.isoformat()
    assert body["source"] == "manual"


def test_amount_is_stored_as_exact_paise(client):
    body = add(client, "Tea", 19.99, "Food")
    assert body["amount"] == 19.99
    row = client.get(f"/api/transactions/{body['id']}").json()
    assert row["amount"] == 19.99


@pytest.mark.parametrize(
    "payload",
    [
        {"description": "Lunch", "amount": 0, "category": "Food"},
        {"description": "Lunch", "amount": -50, "category": "Food"},
        {"description": "Lunch", "amount": 99999999999, "category": "Food"},
        {"description": "", "amount": 50, "category": "Food"},
        {"description": "Lunch", "amount": 50, "category": "Food", "occurred_on": (TODAY + timedelta(days=1)).isoformat()},
        {"description": "Lunch", "amount": "abc", "category": "Food"},
        {"amount": 50, "category": "Food"},
    ],
)
def test_create_transaction_rejects_bad_input(client, payload):
    response = client.post("/api/transactions", json=payload)
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


def test_unknown_category_is_rejected_with_allowed_list(client):
    response = client.post(
        "/api/transactions",
        json={"description": "Lunch", "amount": 50, "category": "Travel"},
    )
    assert response.status_code == 422
    assert "Allowed categories" in response.json()["detail"]
    assert "Food" in response.json()["detail"]


# --------------------------------------------------------------------------- #
# List / filter / paginate
# --------------------------------------------------------------------------- #

def test_list_filters_search_and_pagination(client):
    add(client, "Lunch in canteen", 90, "Food", days_ago=0)
    add(client, "Bus fare", 30, "Transport", days_ago=1)
    add(client, "Snacks", 40, "Food", days_ago=2)
    add(client, "Old lunch", 80, "Food", days_ago=30)

    everything = client.get("/api/transactions").json()
    assert everything["total"] == 4
    assert everything["items"][0]["description"] == "Lunch in canteen"  # newest first

    food = client.get("/api/transactions", params={"category": "food"}).json()
    assert food["total"] == 3

    searched = client.get("/api/transactions", params={"search": "LUNCH"}).json()
    assert [i["description"] for i in searched["items"]] == ["Lunch in canteen", "Old lunch"]

    ranged = client.get(
        "/api/transactions", params={"start_date": iso(2), "end_date": iso(0)}
    ).json()
    assert ranged["total"] == 3

    page = client.get("/api/transactions", params={"limit": 2, "offset": 2}).json()
    assert page["total"] == 4
    assert len(page["items"]) == 2

    bad_range = client.get(
        "/api/transactions", params={"start_date": iso(0), "end_date": iso(5)}
    )
    assert bad_range.status_code == 422


def test_search_treats_wildcards_literally(client):
    add(client, "Lunch", 50, "Food")
    add(client, "100% juice", 40, "Food")
    found = client.get("/api/transactions", params={"search": "%"}).json()
    assert [i["description"] for i in found["items"]] == ["100% juice"]


# --------------------------------------------------------------------------- #
# Update / delete / clear
# --------------------------------------------------------------------------- #

def test_patch_updates_only_given_fields(client):
    created = add(client, "Lunch", 90, "Food")
    response = client.patch(f"/api/transactions/{created['id']}", json={"amount": 95.5})
    assert response.status_code == 200
    body = response.json()
    assert body["amount"] == 95.5
    assert body["description"] == "Lunch"
    assert body["category"] == "Food"


def test_patch_validation_and_missing(client):
    created = add(client, "Lunch", 90, "Food")
    assert client.patch(f"/api/transactions/{created['id']}", json={"amount": 0}).status_code == 422
    assert client.patch(f"/api/transactions/{created['id']}", json={"category": "Nope"}).status_code == 422
    assert client.patch("/api/transactions/99999", json={"amount": 10}).status_code == 404


def test_delete_one_and_clear_all(client):
    a = add(client, "Lunch", 90, "Food")
    b = add(client, "Bus fare", 30, "Transport")

    assert client.delete(f"/api/transactions/{a['id']}").json() == {"deleted": 1}
    assert client.delete(f"/api/transactions/{a['id']}").status_code == 404
    assert client.get("/api/transactions").json()["total"] == 1

    assert client.delete("/api/transactions").json() == {"deleted": 1}
    assert client.get("/api/transactions").json()["total"] == 0
    assert client.delete(f"/api/transactions/{b['id']}").status_code == 404


def test_bulk_is_all_or_nothing(client):
    good = [
        {"description": "Lunch", "amount": 90, "category": "Food"},
        {"description": "Bus fare", "amount": 30, "category": "Transport"},
    ]
    response = client.post("/api/transactions/bulk", json={"items": good, "source": "ai"})
    assert response.status_code == 201
    assert [t["source"] for t in response.json()] == ["ai", "ai"]

    bad = good + [{"description": "Broken", "amount": -1, "category": "Food"}]
    response = client.post("/api/transactions/bulk", json={"items": bad})
    assert response.status_code == 422
    assert client.get("/api/transactions").json()["total"] == 2  # nothing new saved

    response = client.post("/api/transactions/bulk", json={"items": []})
    assert response.status_code == 422


# --------------------------------------------------------------------------- #
# Analytics summary
# --------------------------------------------------------------------------- #

def test_summary_is_empty_and_zero_filled(client):
    body = client.get("/api/analytics/summary").json()
    assert body["totals"]["all_time"] == 0
    assert body["by_category"] == []
    assert len(body["daily"]) == 14
    assert all(day["amount"] == 0 for day in body["daily"])
    assert body["daily"][-1]["date"] == TODAY.isoformat()
    assert body["week"]["change_pct"] is None


def test_summary_totals_and_category_split(client):
    add(client, "Lunch", 50, "Food", days_ago=0)
    add(client, "Bus fare", 30, "Transport", days_ago=0)
    add(client, "Snacks", 60, "Food", days_ago=2)
    add(client, "Old shopping", 500, "Shopping", days_ago=20)

    body = client.get("/api/analytics/summary", params={"days": 14}).json()

    assert body["totals"]["all_time"] == 640
    assert body["totals"]["today"] == 80
    assert body["totals"]["this_week"] == 140
    assert body["totals"]["range"] == 140

    month_start = TODAY.replace(day=1)
    expected_month = 640 if (TODAY - timedelta(days=20)) >= month_start else 140
    assert body["totals"]["this_month"] == expected_month

    by_cat = {c["category"]: c for c in body["by_category"]}
    assert by_cat["Food"]["amount"] == 110
    assert by_cat["Food"]["count"] == 2
    assert by_cat["Food"]["share"] == pytest.approx(110 / 140, abs=0.001)
    assert by_cat["Transport"]["amount"] == 30
    assert "Shopping" not in by_cat  # outside the 14-day window

    assert len(body["daily"]) == 14
    assert body["daily"][-1] == {"date": TODAY.isoformat(), "amount": 80}
    assert body["daily"][-3]["amount"] == 60

    assert {t["description"] for t in body["recent"][:2]} == {"Lunch", "Bus fare"}
    assert len(body["recent"]) <= 5


def test_summary_week_comparison(client):
    add(client, "Lunch", 100, "Food", days_ago=0)
    add(client, "Lunch", 60, "Food", days_ago=8)

    week = client.get("/api/analytics/summary").json()["week"]
    assert week["total"] == 100
    assert week["previous_total"] == 60
    assert week["change_pct"] == pytest.approx(66.7, abs=0.1)


# --------------------------------------------------------------------------- #
# Money Mirror insights
# --------------------------------------------------------------------------- #

def test_insights_empty_state(client):
    body = client.get("/api/analytics/insights").json()
    assert body["limited_data"] is True
    assert body["transaction_count"] == 0
    assert body["insights"][0]["type"] == "empty"


def test_insights_recurring_expense_with_evidence(client):
    if TODAY.day < 4:
        pytest.skip("needs at least 4 days in the current month")
    ids = []
    for days_ago in range(4):
        ids.append(add(client, "Snacks", 45, "Food", days_ago=days_ago)["id"])

    body = client.get("/api/analytics/insights").json()
    recurring = [i for i in body["insights"] if i["type"] == "recurring"]
    assert recurring, body["insights"]
    snack = next(i for i in recurring if "Snacks" in i["title"])
    assert "4 different days" in snack["detail"]
    assert "₹180" in snack["detail"]
    assert snack["metric"]["days"] == 4
    assert snack["metric"]["total"] == 180.0
    assert sorted(snack["evidence_transaction_ids"]) == sorted(ids)
    assert len(snack["evidence"]) == 4
    assert all(e["description"] == "Snacks" for e in snack["evidence"])


def test_insights_week_change_and_positive(client):
    add(client, "Lunch", 100, "Food", days_ago=0)
    add(client, "Lunch", 60, "Food", days_ago=8)

    body = client.get("/api/analytics/insights").json()
    changes = [i for i in body["insights"] if i["type"] == "change"]
    assert changes
    change = changes[0]
    assert change["metric"]["category"] == "Food"
    assert change["metric"]["delta"] == 40.0
    assert change["evidence"], "change insight must carry supporting transactions"

    positives = [i for i in body["insights"] if i["type"] == "positive"]
    assert positives


def test_insights_limited_data_flag(client):
    add(client, "Lunch", 90, "Food", days_ago=0)
    body = client.get("/api/analytics/insights").json()
    assert body["limited_data"] is True
    assert body["transaction_count"] == 1

    add(client, "Bus fare", 30, "Transport", days_ago=0)
    add(client, "Snacks", 40, "Food", days_ago=1)
    assert client.get("/api/analytics/insights").json()["limited_data"] is False


# --------------------------------------------------------------------------- #
# AI: parsing (offline parser path - no key configured)
# --------------------------------------------------------------------------- #

def test_parse_multiple_expenses_in_one_sentence(client):
    response = client.post(
        "/api/ai/parse",
        json={"text": "I spent ₹50 on breakfast, ₹30 on bus fare and ₹60 on snacks."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "local-rules"
    assert body["notice"]  # tells the user the offline parser was used
    assert [(i["description"].lower(), i["amount"], i["category"]) for i in body["items"]] == [
        ("breakfast", 50.0, "Food"),
        ("bus fare", 30.0, "Transport"),
        ("snacks", 60.0, "Food"),
    ]
    assert body["unclear"] == []


@pytest.mark.parametrize(
    "text,description,amount,category",
    [
        ("paid 120 for lunch at canteen", "Lunch at canteen", 120.0, "Food"),
        ("auto 40", "Auto", 40.0, "Transport"),
        ("bought books for 250", "Books", 250.0, "Education"),
        ("Rs. 199.50 for medicines", "Medicines", 199.5, "Healthcare"),
        ("mobile recharge 299", "Mobile recharge", 299.0, "Bills"),
    ],
)
def test_parse_variations(client, text, description, amount, category):
    body = client.post("/api/ai/parse", json={"text": text}).json()
    assert body["items"] == [
        {"description": description, "amount": amount, "category": category}
    ]


def test_parse_never_invents_an_amount(client):
    body = client.post("/api/ai/parse", json={"text": "I went to the canteen today"}).json()
    assert body["items"] == []
    assert body["unclear"]
    assert "No amount" in body["unclear"][0]["reason"]


def test_parse_mixed_clear_and_unclear_parts(client):
    body = client.post(
        "/api/ai/parse", json={"text": "₹50 on lunch and I also went to the library"}
    ).json()
    assert [i["description"] for i in body["items"]] == ["Lunch"]
    assert len(body["unclear"]) == 1
    assert "library" in body["unclear"][0]["text"].lower()


def test_parse_ignores_non_price_numbers(client):
    body = client.post("/api/ai/parse", json={"text": "₹50 on lunch at 8 pm"}).json()
    assert body["items"] == [{"description": "Lunch", "amount": 50.0, "category": "Food"}]


def test_parse_provider_local_has_no_notice(client):
    body = client.post(
        "/api/ai/parse", json={"text": "₹20 on tea", "provider": "local"}
    ).json()
    assert body["source"] == "local-rules"
    assert body["notice"] is None


def test_parse_rejects_empty_text(client):
    assert client.post("/api/ai/parse", json={"text": "   "}).status_code == 422
    assert client.post("/api/ai/parse", json={"text": ""}).status_code == 422


def test_parse_rejects_unknown_provider(client):
    response = client.post("/api/ai/parse", json={"text": "₹20 on tea", "provider": "gpt"})
    assert response.status_code == 422


def test_transcribe_without_key_returns_clear_503(client):
    response = client.post(
        "/api/ai/transcribe",
        files={"file": ("recording.webm", b"fake-audio-bytes", "audio/webm")},
    )
    assert response.status_code == 503
    assert "SARVAM_API_KEY" in response.json()["detail"]


# --------------------------------------------------------------------------- #
# Demo data
# --------------------------------------------------------------------------- #

def test_demo_seed_once_only(client):
    first = client.post("/api/demo/seed")
    assert first.status_code == 200
    assert first.json()["inserted"] > 20

    listing = client.get("/api/transactions", params={"limit": 500}).json()
    assert all(t["source"] == "demo" for t in listing["items"])

    second = client.post("/api/demo/seed")
    assert second.status_code == 409

    # The demo data must produce real insights out of the box.
    insights = client.get("/api/analytics/insights").json()
    types = {i["type"] for i in insights["insights"]}
    assert "recurring" in types
    assert "change" in types
    assert "positive" in types
    assert insights["limited_data"] is False
