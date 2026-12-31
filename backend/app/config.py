"""Environment-driven application configuration."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


_BASE_DIR = Path(__file__).resolve().parents[2]


def _default_database_url() -> str:
    # Vercel Functions have a read-only root filesystem; only /tmp is writable.
    if os.getenv("VERCEL") == "1":
        return "sqlite:////tmp/paisakavach.db"
    return f"sqlite:///{(_BASE_DIR / 'backend' / 'paisakavach.db').as_posix()}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    log_level: str = "INFO"

    database_url: str = _default_database_url()
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    enable_tamper_demo: bool = True
    store_minimized_check_previews: bool = True
    demo_reviewer_label: str = "Demo Reviewer"

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
        return origins or ["http://localhost:5173", "http://127.0.0.1:5173"]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
