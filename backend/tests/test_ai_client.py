from __future__ import annotations

import pytest

from app.ai.client import ModelConfigurationError, ModelSettings


def test_model_settings_prefers_generic_key_over_dashscope_fallback(monkeypatch):
    monkeypatch.setenv("AI_API_KEY", "generic-key")
    monkeypatch.setenv("DASHSCOPE_API_KEY", "fallback-key")
    monkeypatch.setenv("AI_BASE_URL", "https://models.example.test/v1")
    monkeypatch.setenv("AI_MODEL", "chart-model")

    settings = ModelSettings.from_environment()

    assert settings.api_key == "generic-key"
    assert settings.base_url == "https://models.example.test/v1"
    assert settings.model == "chart-model"


def test_model_settings_uses_dashscope_key_when_generic_key_is_missing(monkeypatch):
    monkeypatch.delenv("AI_API_KEY", raising=False)
    monkeypatch.setenv("DASHSCOPE_API_KEY", "fallback-key")
    monkeypatch.setenv("AI_BASE_URL", "https://models.example.test/v1")
    monkeypatch.setenv("AI_MODEL", "chart-model")

    assert ModelSettings.from_environment().api_key == "fallback-key"


def test_missing_model_key_has_actionable_error(monkeypatch):
    monkeypatch.delenv("AI_API_KEY", raising=False)
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    monkeypatch.setenv("AI_BASE_URL", "https://models.example.test/v1")
    monkeypatch.setenv("AI_MODEL", "chart-model")

    with pytest.raises(ModelConfigurationError, match="AI_API_KEY"):
        ModelSettings.from_environment()


def test_timeout_defaults_to_sixty_seconds(monkeypatch):
    monkeypatch.setenv("AI_API_KEY", "generic-key")
    monkeypatch.setenv("AI_BASE_URL", "https://models.example.test/v1")
    monkeypatch.setenv("AI_MODEL", "chart-model")
    monkeypatch.delenv("AI_REQUEST_TIMEOUT_SECONDS", raising=False)

    assert ModelSettings.from_environment().timeout_seconds == 60
