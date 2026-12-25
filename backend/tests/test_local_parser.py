"""Unit tests for the offline parser and the money formatting helpers."""

from __future__ import annotations

from app.analytics.calculations import format_inr
from app.services.local_parser import guess_category, parse_expenses


def test_guess_category_matches_whole_words_only():
    assert guess_category("Breakfast") == "Food"
    assert guess_category("Teacher's lecture") == "Other"  # "tea" must not match "teacher"
    assert guess_category("Bus fare") == "Transport"
    assert guess_category("Xerox of notes") == "Education"
    assert guess_category("Random thing") == "Other"


def test_parse_returns_unclear_when_nothing_parses():
    items, unclear = parse_expenses("hello there")
    assert items == []
    assert len(unclear) == 1


def test_parse_handles_rupee_symbol_variants():
    items, unclear = parse_expenses("₹45 breakfast; 30 rs bus fare; 20 rupees tea")
    assert unclear == []
    assert [i["amount"] for i in items] == [45.0, 30.0, 20.0]


def test_parse_rejects_absurd_amount():
    items, unclear = parse_expenses("₹99999999999 on a phone")
    assert items == []
    assert unclear and "limit" in unclear[0]["reason"].lower()


def test_parse_description_only_segment_is_unclear():
    items, unclear = parse_expenses("₹50 on lunch and snacks")
    # "snacks" has no amount of its own -> must be asked about, not guessed
    assert len(items) == 1
    assert unclear and "snacks" in unclear[0]["text"].lower()


def test_format_inr_uses_indian_grouping():
    assert format_inr(50_000) == "₹500"
    assert format_inr(123_456_00) == "₹1,23,456"
    assert format_inr(1999) == "₹19.99"
    assert format_inr(0) == "₹0"
