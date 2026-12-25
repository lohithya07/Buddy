"""Shared pytest fixtures.

Each test gets a fresh SQLite file and no Sarvam API key, so the offline
parser path is what runs. No test ever reaches the network.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test_budget_buddy.db"))
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
