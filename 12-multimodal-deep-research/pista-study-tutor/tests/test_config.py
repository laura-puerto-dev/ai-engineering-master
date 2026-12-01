from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from pista.config import Settings

ENV_VARS = [
    "GEMINI_API_KEY",
    "MULTIMODAL_MODEL_ID",
    "OPENAI_API_KEY",
    "TTS_MODEL_ID",
    "TTS_VOICE",
    "RESEARCH_MODEL_ID",
    "POLL_INTERVAL_S",
    "MAX_POLL_ATTEMPTS",
    "MAX_POLL_SECONDS",
    "MAX_QUESTIONS_PER_SESSION",
    "STORAGE_ROOT",
]

MODEL_ID_FIELDS = ["multimodal_model_id", "tts_model_id", "tts_voice", "research_model_id"]
INTEGER_FIELDS = [
    "poll_interval_s",
    "max_poll_attempts",
    "max_poll_seconds",
    "max_questions_per_session",
]


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)


def _settings(**overrides: Any) -> Settings:
    overrides.setdefault("gemini_api_key", "gemini-key")
    overrides.setdefault("openai_api_key", "openai-key")
    return Settings(_env_file=None, **overrides)  # type: ignore[call-arg]


def test_loads_with_required_fields_and_applies_documented_defaults() -> None:
    settings = _settings()

    assert settings.multimodal_model_id == "gemini-3.8-flash"
    assert settings.tts_model_id == "gpt-4o-mini-tts"
    assert settings.tts_voice == "alloy"
    assert settings.research_model_id == "gpt-6.2-astra"
    assert settings.poll_interval_s == 30
    assert settings.max_poll_attempts == 20
    assert settings.max_poll_seconds == 900
    assert settings.max_questions_per_session == 20
    assert settings.storage_root == Path("data/demo")


def test_reads_overrides_from_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    monkeypatch.setenv("STORAGE_ROOT", "data/private")
    monkeypatch.setenv("MAX_QUESTIONS_PER_SESSION", "5")

    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.storage_root == Path("data/private")
    assert settings.max_questions_per_session == 5


@pytest.mark.parametrize("field", ["gemini_api_key", "openai_api_key"])
def test_api_keys_never_appear_in_repr_or_str(field: str) -> None:
    settings = _settings(**{field: "canary-secret-value"})

    assert "canary-secret-value" not in repr(settings)
    assert "canary-secret-value" not in str(settings)


def test_secret_value_never_appears_in_validation_error_text() -> None:
    # hide_input_in_errors hides the invalid value of the field that actually
    # failed. This only checks str(ValidationError); it says nothing about
    # e.errors(), which still returns the raw input by default (see the
    # comment on Settings.model_config).
    with pytest.raises(ValidationError) as exc_info:
        _settings(poll_interval_s="canary-invalid-value")

    assert "canary-invalid-value" not in str(exc_info.value)


@pytest.mark.parametrize("field", ["gemini_api_key", "openai_api_key"])
def test_credential_value_never_appears_in_validation_error_when_another_field_fails(
    field: str,
) -> None:
    # Even when the credential itself is valid, a ValidationError triggered
    # by an unrelated field must not echo the credential's value anywhere in
    # its str() representation.
    with pytest.raises(ValidationError) as exc_info:
        _settings(**{field: "canary-credential-should-not-leak"}, poll_interval_s="not-a-number")

    assert "canary-credential-should-not-leak" not in str(exc_info.value)


def test_missing_gemini_api_key_raises_validation_error() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, openai_api_key="openai-key")  # type: ignore[call-arg]


def test_missing_openai_api_key_raises_validation_error() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, gemini_api_key="gemini-key")  # type: ignore[call-arg]


@pytest.mark.parametrize("field", ["gemini_api_key", "openai_api_key"])
def test_blank_api_key_is_rejected(field: str) -> None:
    with pytest.raises(ValidationError):
        _settings(**{field: "   "})


@pytest.mark.parametrize("field", MODEL_ID_FIELDS)
def test_blank_model_id_is_rejected(field: str) -> None:
    with pytest.raises(ValidationError):
        _settings(**{field: ""})


@pytest.mark.parametrize("field", INTEGER_FIELDS)
@pytest.mark.parametrize("value", [0, -1])
def test_non_positive_integer_settings_are_rejected(field: str, value: int) -> None:
    with pytest.raises(ValidationError):
        _settings(**{field: value})


def test_non_integer_value_for_integer_setting_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _settings(poll_interval_s="not-a-number")


def test_storage_root_is_coerced_to_path() -> None:
    settings = _settings(storage_root="data/private")

    assert isinstance(settings.storage_root, Path)
    assert settings.storage_root == Path("data/private")
