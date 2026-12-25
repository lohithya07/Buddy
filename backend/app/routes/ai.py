"""AI endpoints: natural-language expense parsing and voice transcription."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from ..config import get_settings
from ..database.db import get_db
from ..schemas.ai import ParseRequest, ParseResponse, TranscribeResponse
from ..services.ai_parser import parse_local, parse_with_sarvam
from ..services.sarvam import SarvamError, transcribe_audio

router = APIRouter(prefix="/api/ai", tags=["ai"])

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB - a 30 s clip is far smaller

# Language codes accepted by Saaras v4 for speech-to-text; "unknown" auto-detects.
ALLOWED_LANGUAGE_CODES = {
    "unknown", "en-IN", "hi-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN",
    "od-IN", "pa-IN", "ta-IN", "te-IN", "as-IN", "ur-IN", "ne-IN", "kok-IN",
    "ks-IN", "sd-IN", "sa-IN", "sat-IN", "mni-IN", "brx-IN", "mai-IN", "doi-IN",
}


@router.post("/parse", response_model=ParseResponse)
def parse_expenses(payload: ParseRequest, conn: sqlite3.Connection = Depends(get_db)):
    """Turn a sentence like "I spent ₹50 on breakfast" into structured items.

    With a Sarvam API key set and provider="auto", Sarvam-105B does the
    extraction. Without a key (or with provider="local"), the built-in offline
    rule parser is used. Either way the user confirms before anything is saved.
    """
    settings = get_settings()
    categories = [
        r["name"] for r in conn.execute("SELECT name FROM categories ORDER BY sort_order")
    ]

    if payload.provider == "local" or not settings.sarvam_configured:
        items, unclear = parse_local(payload.text)
        notice = None
        if payload.provider == "auto":
            notice = "Using the built-in offline parser (SARVAM_API_KEY is not set on the backend)."
        return ParseResponse(
            items=items, unclear=unclear, source="local-rules", model=None, notice=notice
        )

    try:
        items, unclear = parse_with_sarvam(payload.text, settings, categories)
    except SarvamError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    return ParseResponse(
        items=items, unclear=unclear, source="sarvam", model=settings.sarvam_chat_model
    )


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(
    file: UploadFile = File(...),
    language_code: str = Form(default="unknown"),
):
    """Transcribe a short voice recording (<= 30 s) with Sarvam Saaras v4."""
    settings = get_settings()
    if not settings.sarvam_configured:
        raise HTTPException(
            status_code=503,
            detail=(
                "Voice transcription needs a Sarvam API key. Add SARVAM_API_KEY to "
                "backend/.env, restart the backend, then try again. Text entry works "
                "without a key."
            ),
        )
    if language_code not in ALLOWED_LANGUAGE_CODES:
        raise HTTPException(status_code=422, detail=f"Unsupported language_code '{language_code}'.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="The recording is empty. Try recording again.")
    if len(content) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="The recording is too large (max 10 MB).")

    try:
        result = transcribe_audio(
            settings, file.filename, content, file.content_type, language_code
        )
    except SarvamError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    transcript = (result["transcript"] or "").strip()
    if not transcript:
        raise HTTPException(
            status_code=422,
            detail="No speech was detected in the recording. Try again a little closer to the mic.",
        )
    return TranscribeResponse(
        transcript=transcript, language_code=result.get("language_code"), model=settings.sarvam_stt_model
    )
