"""
Application configuration settings.

This module centralizes all environment-based configuration for the
Traffic Monitoring AI backend.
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
    
    # CORS
    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # Database
    DATABASE_URL: str = (
        "postgresql+psycopg://postgres:password@localhost:5432/traffic_monitoring_ai"
    )
    DB_ECHO: bool = False
    
    # Storage
    UPLOAD_DIR: str = "storage/uploads"
    MAX_VIDEO_SIZE_MB: int = 500
    
     # Storage
    UPLOAD_DIR: str = "storage/uploads"
    FRAMES_DIR: str = "storage/frames"
    MAX_VIDEO_SIZE_MB: int = 500


    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )
    
     # AI processing
    AI_MODEL_PATH: str = "yolo26n.pt"
    AI_TRACKER_CONFIG: str = "bytetrack.yaml"
    AI_CONFIDENCE: float = 0.25
    AI_IOU: float = 0.7
    AI_OUTPUT_DIR: str = "storage/ai_outputs"
    
   
    

@lru_cache
def get_settings() -> Settings:
    """
    Return cached application settings.
    """

    return Settings()
 