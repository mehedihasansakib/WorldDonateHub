from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

class Settings(BaseSettings):
    APP_NAME: str = "DonateHub"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

UPLOAD_DIR: Path = Path("private_uploads")
MAX_UPLOAD_SIZE: int = 5 * 1024 * 1024  # 5 MB

STRIPE_SECRET_KEY: str
STRIPE_WEBHOOK_SECRET: str

FRONTEND_SUCCESS_URL: str = (
    "http://localhost:5173/donation/success"
)
FRONTEND_CANCEL_URL: str = (
    "http://localhost:5173/donation/cancel"
)