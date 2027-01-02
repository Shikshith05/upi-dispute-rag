"""Settings for all tests in this folder."""

import pytest


@pytest.fixture(autouse=True)
def no_real_llm(monkeypatch):
    """Remove the LLM settings, so no test can call a real API even if .env exists."""
    for name in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
