from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import PositiveInt, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        # Keeps invalid input values out of str(ValidationError) (the
        # human-readable message). It does NOT cover every way to inspect a
        # ValidationError: e.errors() still returns the raw input by default
        # (pass include_input=False there too if that path is ever used).
        hide_input_in_errors=True,
    )

    gemini_api_key: SecretStr
    multimodal_model_id: str = "gemini-3.8-flash"
    openai_api_key: SecretStr
    tts_model_id: str = "gpt-4o-mini-tts"
    tts_voice: str = "alloy"
    research_model_id: str = "gpt-6.2-astra"
    poll_interval_s: PositiveInt = 30
    max_poll_attempts: PositiveInt = 20
    max_poll_seconds: PositiveInt = 900
    max_questions_per_session: PositiveInt = 20
    storage_root: Path = Path("data/demo")

    @field_validator("gemini_api_key", "openai_api_key")
    @classmethod
    def _reject_blank_secret(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            raise ValueError("must not be blank")
        return value

    @field_validator("multimodal_model_id", "tts_model_id", "tts_voice", "research_model_id")
    @classmethod
    def _reject_blank_str(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
