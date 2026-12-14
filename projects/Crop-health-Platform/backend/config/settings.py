# backend/config/settings.py

import os
import tempfile
from typing import List, Literal, Optional, Union

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = Field(
        default="postgresql+psycopg2://postgres:postgres@localhost:5432/cropguard",
        description="PostgreSQL / PostGIS connection string",
    )

    # Environment
    APP_ENV: Literal[
        "development",
        "testing",
        "production",
    ] = "development"

    DEBUG: bool = True

    API_V1_PREFIX: str = "/api/v1"

    # CORS (comma-separated in .env, or JSON list)
    CORS_ORIGINS: Union[List[str], str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:3001",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:3001",
            "http://localhost:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:5174",
        ]
    )

    # Media & Storage
    MEDIA_BASE_URL: str = "http://localhost:8000"
    BACKEND_PUBLIC_HOST: str = "http://localhost:8000"
    STORAGE_DIR: str = "data/uploads"
    MEDIA_ROOT: str = "data/uploads"
    MAX_IMAGE_BYTES: int = 10_485_760
    MAX_MEDIA_AGE_SECONDS: int = 3600
    AI_MODEL_PATH: str = "data/models/best.pt"

    # Auth (HMAC-signed farmer tokens; not a replacement identity store)
    SECRET_KEY: str = "dev-only-change-in-production"
    TOKEN_EXPIRATION_HOURS: int = 24
    DEV_OTP_CODE: str = "123456"

    # Twilio (SMS & IVR Call)
    TWILIO_ACCOUNT_SID: Optional[str] = None
    TWILIO_AUTH_TOKEN: Optional[str] = None
    TWILIO_FROM_NUMBER: str = "+15551234567"

    # Demo Mode Configuration
    DEMO_MODE: bool = True
    DEMO_SMS_NUMBER: str = "+918870210307"

    # Google Cloud TTS
    GOOGLE_APPLICATION_CREDENTIALS: Optional[str] = None
    TTS_TEMP_DIR: str = os.path.join(tempfile.gettempdir(), "crop-health-tts")
    TTS_TEMP_MAX_AGE_SECONDS: int = 3600
    TTS_MAX_INPUT_BYTES: int = 5000
    TTS_VOICE_EN: str = "en-IN-Standard-A"
    TTS_VOICE_HI: str = "hi-IN-Standard-A"
    TTS_VOICE_MR: str = "mr-IN-Standard-A"

    # Surveillance & Hotspot Engine Thresholds
    HOTSPOT_THRESHOLD_COUNT: int = 5
    HOTSPOT_RADIUS_KM: float = 5.0
    RISK_SCORE_ALERT_THRESHOLD: float = 70.0
    MONITOR_INTERVAL_SECONDS: int = 900

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Union[str, List[str]]) -> List[str]:
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                import json

                parsed = json.loads(stripped)
                return [str(item) for item in parsed]
            return [part.strip() for part in stripped.split(",") if part.strip()]
        return [
            "http://localhost:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:5174",
        ]


settings = Settings()