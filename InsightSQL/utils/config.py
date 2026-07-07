"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv(override=True)


class Settings:
    """Runtime settings for database and LLM access."""

    @property
    def database_url(self) -> str:
        load_dotenv(override=True)
        return os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg2://postgres:postgres@localhost:5432/insightsql",
        )

    @property
    def gemini_api_key(self) -> str | None:
        load_dotenv(override=True)
        return os.getenv("GEMINI_API_KEY") or None

    @property
    def gemini_model(self) -> str:
        load_dotenv(override=True)
        return os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    @property
    def sql_max_retries(self) -> int:
        load_dotenv(override=True)
        return int(os.getenv("SQL_MAX_RETRIES", "2"))

    @property
    def llm_provider(self) -> str:
        load_dotenv(override=True)
        return os.getenv("LLM_PROVIDER", "gemini").lower()

    @property
    def deepseek_api_key(self) -> str | None:
        load_dotenv(override=True)
        return os.getenv("DEEPSEEK_API_KEY") or None

    @property
    def deepseek_api_url(self) -> str:
        load_dotenv(override=True)
        return os.getenv(
            "DEEPSEEK_API_URL",
            "https://opencode.ai/zen/v1/chat/completions",
        )

    @property
    def deepseek_model(self) -> str:
        load_dotenv(override=True)
        return os.getenv("DEEPSEEK_MODEL", "north-mini-code-free")


settings = Settings()
