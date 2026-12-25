"""Offline rule-based expense parser.

Used when SARVAM_API_KEY is not set, or when the user explicitly asks for the
offline parser. It understands sentences like:

    "I spent ₹50 on breakfast, ₹30 on bus fare and ₹60 on snacks."

It never guesses: a part of the sentence without a usable amount or a
description is returned under ``unclear`` so the app can ask the user.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

MAX_ITEM_AMOUNT = Decimal("10000000")  # ₹1 crore, same ceiling as the API

# Order matters: the first category with a matching keyword wins.
CATEGORY_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    (
        "Food",
        (
            "breakfast", "lunch", "dinner", "snack", "snacks", "tea", "coffee", "chai",
            "canteen", "mess", "restaurant", "swiggy", "zomato", "biryani", "meal",
            "tiffin", "juice", "fruit", "fruits", "milk", "dosa", "idli", "samosa",
            "pizza", "burger", "food", "curd", "egg", "eggs", "paneer", "chicken",
            "rice", "roti", "sandwich", "maggi", "noodles", "chocolate", "ice cream",
            "cool drink", "soft drink", "water bottle",
        ),
    ),
    (
        "Transport",
        (
            "bus", "auto", "cab", "taxi", "metro", "train", "petrol", "fuel", "uber",
            "ola", "rickshaw", "fare", "ticket", "tickets", "parking", "toll", "diesel",
            "bike", "scooter", "travel", "flight", "train ticket", "bus pass",
        ),
    ),
    (
        "Healthcare",
        (
            "medicine", "medicines", "doctor", "hospital", "tablet", "tablets",
            "pharmacy", "medical", "clinic", "lab test", "dentist", "fever", "cold",
            "checkup", "check-up", "insurance",
        ),
    ),
    (
        "Education",
        (
            "book", "books", "fee", "fees", "exam", "stationery", "pen", "notebook",
            "tuition", "course", "xerox", "print", "prints", "printing", "college",
            "semester", "assignment", "photocopy", "notes", "classes", "library",
        ),
    ),
    (
        "Shopping",
        (
            "clothes", "shirt", "tshirt", "jeans", "shoes", "amazon", "flipkart",
            "myntra", "shopping", "bag", "watch", "gift", "dress", "sandal", "slippers",
            "earphones", "charger", "accessories",
        ),
    ),
    (
        "Entertainment",
        (
            "movie", "movies", "cinema", "game", "games", "netflix", "spotify",
            "concert", "party", "outing", "bowling", "arcade", "prime", "youtube",
            "subscription", "picnic",
        ),
    ),
    (
        "Bills",
        (
            "recharge", "electricity", "internet", "wifi", "bill", "bills", "rent",
            "gas", "cylinder", "postpaid", "dth", "broadband", "water bill",
            "mobile bill", "hostel rent",
        ),
    ),
]

# Leading words that are never part of the expense description.
_LEADING_FILLERS = {
    "i", "we", "my", "me", "our", "spent", "spend", "paid", "pay", "bought", "buy",
    "on", "for", "of", "to", "at", "just", "also", "and", "then", "today", "yesterday",
    "had", "have", "has", "took", "gave", "it", "was", "were", "is", "a", "an", "the",
    "total", "around", "about", "approx", "approximately",
}
_TRAILING_FILLERS = {"for", "on", "at", "of", "to", "today", "yesterday", "only", "each"}

_AMOUNT_PREFIXED = re.compile(r"(?:₹|rs\.?|inr)\s*(\d{1,9}(?:\.\d{1,2})?)", re.I)
_AMOUNT_SUFFIXED = re.compile(r"(\d{1,9}(?:\.\d{1,2})?)\s*(?:rupees?|rs\.?|₹|/-)", re.I)
_BARE_NUMBER = re.compile(r"(?<![\w.])(\d{1,9}(?:\.\d{1,2})?)(?![\w.%])")
_UNIT_AFTER = re.compile(
    r"^\s*(?:am|pm|%|percent|km|kms|kg|g|hrs?|hours?|mins?|minutes?|days?|weeks?|"
    r"months?|years?|st|nd|rd|th|:\d)",
    re.I,
)
_SPLIT = re.compile(r"[,;\n]|\band\b|\bthen\b|\balso\b|\.\s+|।", re.I)


def guess_category(description: str) -> str:
    """Pick a category from keywords in the description; 'Other' if none match."""
    words = re.sub(r"[^a-z]+", " ", description.lower()).split()
    padded = " " + " ".join(words) + " "
    for category, keywords in CATEGORY_KEYWORDS:
        for keyword in keywords:
            if " " in keyword:
                if keyword in padded:
                    return category
            elif f" {keyword} " in padded or f" {keyword}s " in padded:
                return category
    return "Other"


def _clean_description(segment: str, amount_match: re.Match | None) -> str:
    text = segment
    if amount_match is not None:
        text = text[: amount_match.start()] + " " + text[amount_match.end():]
    text = re.sub(r"[₹]|(?<![a-z])(?:rs\.?|inr|rupees?)(?![a-z])", " ", text, flags=re.I)
    # "at 8 pm", "2 kg", "50%" are not part of the expense description either
    text = re.sub(
        r"\b\d+(?:\.\d+)?\s*(?:am|pm|%|percent|km|kms|kg|g|hrs?|hours?|mins?|minutes?|"
        r"days?|weeks?|months?|years?)\b",
        " ",
        text,
        flags=re.I,
    )
    words = re.sub(r"[^A-Za-z0-9' -]+", " ", text).split()
    while words and words[0].lower() in _LEADING_FILLERS:
        words.pop(0)
    while words and words[-1].lower() in _TRAILING_FILLERS:
        words.pop()
    cleaned = " ".join(words).strip(" -'")
    if not cleaned:
        return ""
    return (cleaned[0].upper() + cleaned[1:])[:120]


def _find_amount(segment: str) -> re.Match | None:
    for pattern in (_AMOUNT_PREFIXED, _AMOUNT_SUFFIXED):
        match = pattern.search(segment)
        if match:
            return match
    for match in _BARE_NUMBER.finditer(segment):
        if _UNIT_AFTER.match(segment[match.end():]):
            continue  # "at 8 pm", "2 kg", "50%" are not prices
        return match
    return None


def parse_expenses(text: str) -> tuple[list[dict], list[dict]]:
    """Return (items, unclear) from a free-text expense description."""
    items: list[dict] = []
    unclear: list[dict] = []

    for raw_segment in _SPLIT.split(text):
        segment = raw_segment.strip()
        if not segment:
            continue
        amount_match = _find_amount(segment)
        if amount_match is None:
            if len(re.sub(r"[^A-Za-z]", "", segment)) >= 2:
                unclear.append(
                    {
                        "text": segment,
                        "reason": "No amount found. Tell me how much it cost.",
                    }
                )
            continue

        try:
            amount = Decimal(amount_match.group(1))
        except (InvalidOperation, AttributeError):
            amount = None

        description = _clean_description(segment, amount_match)

        if amount is None or amount <= 0:
            unclear.append({"text": segment, "reason": "That amount does not look right. Please check it."})
            continue
        if amount > MAX_ITEM_AMOUNT:
            unclear.append({"text": segment, "reason": "That amount is larger than the limit (₹1 crore). Please check it."})
            continue
        if not description:
            unclear.append({"text": segment, "reason": "Tell me what this amount was for."})
            continue

        items.append(
            {
                "description": description,
                "amount": float(amount),
                "category": guess_category(description),
            }
        )

    if not items and not unclear:
        unclear.append(
            {"text": text.strip(), "reason": "I could not find an expense in that. Try: “I spent ₹50 on lunch”."}
        )
    return items, unclear
