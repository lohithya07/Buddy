"""Expense parsing: Sarvam-105B when a key is configured, offline rules otherwise.

The model only extracts structure; Python validates every field (amount > 0,
category must exist, description non-empty) and the user confirms each item on
the Add Expense screen before anything is saved.
"""

from __future__ import annotations

import json
import re
from decimal import Decimal, InvalidOperation

from ..config import Settings, today_local
from . import local_parser
from .sarvam import SarvamError, chat_completion

MAX_ITEMS = 20
MAX_ITEM_AMOUNT = Decimal("10000000")  # ₹1 crore

SYSTEM_PROMPT = """You extract expense records from a user's message about their spending.
Reply with JSON only - no prose, no markdown fences - in exactly this shape:
{{"transactions":[{{"description":"...","amount":50,"category":"Food"}}],"unclear":[{{"text":"...","reason":"..."}}]}}

Rules:
- "category" must be one of: {categories}.
- "amount" is a number in Indian rupees, no currency symbol.
- "description" is 2-5 words taken from the user's own words (for example "Breakfast", "Bus fare").
- One transaction per expense the user mentions, even when several are in one sentence.
- Never invent an amount or an expense. If part of the message has no clear amount, or is not an expense, put that part in "unclear" with a short reason instead.
- Today's date is {today}."""


def parse_local(text: str) -> tuple[list[dict], list[dict]]:
    return local_parser.parse_expenses(text)


def _match_category(name: object, allowed: list[str]) -> str:
    wanted = str(name or "").strip().lower()
    for category in allowed:
        if category.lower() == wanted:
            return category
    return "Other"


def _extract_json(reply: str) -> dict:
    text = reply.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[A-Za-z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise SarvamError(None, "The AI reply was not valid JSON. Try again, or use the offline parser.")
    try:
        parsed = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        raise SarvamError(None, "The AI reply could not be read. Try again, or use the offline parser.")
    if not isinstance(parsed, dict):
        raise SarvamError(None, "The AI reply was not in the expected format. Try again, or use the offline parser.")
    return parsed


def parse_with_sarvam(text: str, settings: Settings, categories: list[str]) -> tuple[list[dict], list[dict]]:
    system = SYSTEM_PROMPT.format(categories=", ".join(categories), today=today_local().isoformat())
    reply = chat_completion(
        settings,
        [{"role": "system", "content": system}, {"role": "user", "content": text}],
        max_tokens=800,
    )
    payload = _extract_json(reply)

    items: list[dict] = []
    unclear: list[dict] = []

    raw_items = payload.get("transactions")
    for raw in (raw_items if isinstance(raw_items, list) else [])[:MAX_ITEMS]:
        if not isinstance(raw, dict):
            continue
        description = " ".join(str(raw.get("description") or "").split())[:120]
        try:
            amount = Decimal(str(raw.get("amount")))
        except (InvalidOperation, ValueError):
            amount = None
        valid_amount = (
            amount is not None
            and amount.is_finite()
            and 0 < amount <= MAX_ITEM_AMOUNT
        )
        if not valid_amount or not description:
            unclear.append(
                {
                    "text": description or str(raw.get("text") or "Unrecognised item")[:200],
                    "reason": "The AI could not confirm an amount and description for this item.",
                }
            )
            continue
        items.append(
            {
                "description": description[0].upper() + description[1:],
                "amount": float(amount.quantize(Decimal("0.01"))),
                "category": _match_category(raw.get("category"), categories),
            }
        )

    raw_unclear = payload.get("unclear")
    for raw in raw_unclear if isinstance(raw_unclear, list) else []:
        if isinstance(raw, dict):
            unclear.append(
                {
                    "text": str(raw.get("text") or "")[:200],
                    "reason": str(raw.get("reason") or "Please check this part.")[:200],
                }
            )
        elif isinstance(raw, str) and raw.strip():
            unclear.append({"text": raw[:200], "reason": "Please check this part."})

    if not items and not unclear:
        unclear.append(
            {"text": text, "reason": "I could not find an expense in that. Try: “I spent ₹50 on lunch”."}
        )
    return items, unclear
