"""Budget Buddy API entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .database.db import init_db
from .routes import ai, analytics, budgets, categories, demo, goals, transactions

APP_VERSION = "0.5.0"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Budget Buddy API",
    version=APP_VERSION,
    description=(
        "Backend for Budget Buddy, an AI-powered financial awareness companion. "
        "All totals and insights are calculated in Python from stored transactions; "
        "the AI only parses natural-language input."
    ),
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """Turn pydantic's error list into one readable sentence for the UI."""
    parts: list[str] = []
    for error in exc.errors():
        location = ".".join(
            str(p) for p in error.get("loc", ()) if p not in ("body", "query", "path")
        )
        message = str(error.get("msg", "Invalid value")).replace("Value error, ", "")
        parts.append(f"{location}: {message}" if location else message)
    detail = "; ".join(parts) or "Invalid request."
    return JSONResponse(status_code=422, content={"detail": detail})


@app.get("/api/health")
def health():
    settings = get_settings()
    return {
        "status": "ok",
        "version": APP_VERSION,
        "ai": {
            "configured": settings.sarvam_configured,
            "mode": "sarvam" if settings.sarvam_configured else "local-rules",
            "chat_model": settings.sarvam_chat_model,
            "stt_model": settings.sarvam_stt_model,
        },
    }


@app.get("/")
def root():
    return {"name": "Budget Buddy API", "version": APP_VERSION, "docs": "/docs"}


app.include_router(categories.router)
app.include_router(transactions.router)
app.include_router(analytics.router)
app.include_router(goals.router)
app.include_router(budgets.router)
app.include_router(ai.router)
app.include_router(demo.router)
