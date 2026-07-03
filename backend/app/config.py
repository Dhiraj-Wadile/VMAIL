from typing import Literal

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "VMAIL - Voice Email for Visually Impaired"
    VERSION: str = "2.1.0"
    DEBUG: bool = False
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    DATABASE_URL: str = "sqlite:///./vmail.db"

    SMTP_SERVER: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True

    IMAP_SERVER: str = "imap.gmail.com"
    IMAP_PORT: int = 993
    IMAP_USE_SSL: bool = True

    STT_LANGUAGE: str = "en-US"
    STT_TIMEOUT: int = 5
    STT_PHRASE_LIMIT: int = 10
    TTS_RATE: int = 150
    TTS_VOLUME: float = 1.0

    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 30
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    FRONTEND_URL: str = "http://localhost:5173"

    FACE_SIMILARITY_THRESHOLD: float = 0.40
    FACE_MAX_REGISTRATION_FRAMES: int = 5
    FACE_LIVENESS_ENABLED: bool = True
    FACE_QUALITY_THRESHOLD: float = 0.3

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-3.5-turbo"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"


settings = Settings()
