"""
Application configuration settings.

This module centralizes all environment-based configuration for the
Traffic Monitoring AI backend.

Rules:
- Do not hardcode secrets in the codebase.
- Use environment variables for values that change between environments.
- Keep this file focused only on configuration.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables or .env file.
    """

    APP_NAME: str = "Traffic Monitoring AI API"
    APP_VERSION: str = "0.1.0"
    APP_DESCRIPTION: str = "Backend API for counting vehicles from uploaded road videos."

    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    API_PREFIX: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )


@lru_cache
def get_settings() -> Settings:
    """
    Return cached application settings.

    lru_cache prevents re-reading the environment on every import/use.
    """

    return Settings()