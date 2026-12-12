"""Shared test setup: use a separate temp folder and never call the real Gemini API."""

import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402


@pytest.fixture(autouse=True)
def safe_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "TEMP_FOLDER", tmp_path / "temp_data")
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")
