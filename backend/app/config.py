"""Application configuration, read from the environment (and backend/.env)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    """Load backend/.env into os.environ without overwriting real env vars."""
    env_file = BACKEND_DIR / ".env"
    if not env_file.exists():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


@dataclass(frozen=True)
class Settings:
    database_path: Path
    timezone: str
    cors_origins: tuple[str, ...]
    sarvam_api_key: str
    sarvam_base_url: str
    sarvam_chat_model: str
    sarvam_stt_model: str
    sarvam_timeout_seconds: float

    @property
    def sarvam_configured(self) -> bool:
        return bool(self.sarvam_api_key)

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)


def get_settings() -> Settings:
    default_db = BACKEND_DIR / "data" / "budget_buddy.db"
    db_path = Path(os.environ.get("DATABASE_PATH") or str(default_db))
    origins = os.environ.get(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    )
    return Settings(
        database_path=db_path,
        timezone=os.environ.get("APP_TIMEZONE", "Asia/Kolkata"),
        cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
        sarvam_api_key=os.environ.get("SARVAM_API_KEY", "").strip(),
        sarvam_base_url=os.environ.get("SARVAM_BASE_URL", "https://api.sarvam.ai").rstrip("/"),
        sarvam_chat_model=os.environ.get("SARVAM_CHAT_MODEL", "sarvam-105b"),
        sarvam_stt_model=os.environ.get("SARVAM_STT_MODEL", "saaras:v4"),
        sarvam_timeout_seconds=float(os.environ.get("SARVAM_TIMEOUT_SECONDS", "30")),
    )


def today_local() -> date:
    """Today's date in the app timezone (Asia/Kolkata by default)."""
    return datetime.now(get_settings().tz).date()
