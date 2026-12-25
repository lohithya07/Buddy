"""Schemas for the AI endpoints (parse + transcribe)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ParseRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    provider: Literal["auto", "local"] = "auto"

    @field_validator("text")
    @classmethod
    def _text(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Tell me what you spent first")
        return cleaned


class ParsedItem(BaseModel):
    description: str
    amount: float
    category: str


class UnclearItem(BaseModel):
    text: str
    reason: str


class ParseResponse(BaseModel):
    items: list[ParsedItem]
    unclear: list[UnclearItem]
    source: str  # "local-rules" or "sarvam"
    model: str | None = None
    notice: str | None = None


class TranscribeResponse(BaseModel):
    transcript: str
    language_code: str | None = None
    model: str
