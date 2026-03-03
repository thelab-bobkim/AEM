import os
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "AEM - 경비관리 자동화 시스템"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Database
    DATABASE_URL: str = "postgresql://aem_user:aem_password@localhost:5432/aem_db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Daou Office API
    DAOU_BASE_URL: str = "https://api.daouoffice.com"
    DAOU_CLIENT_ID: str = ""
    DAOU_CLIENT_SECRET: str = ""
    DAOU_CALLBACK_URL: str = ""  # e.g. https://your-domain.com/api/v1/callbacks/daou

    # Google Vision API
    GOOGLE_APPLICATION_CREDENTIALS: str = ""  # Path to service account JSON

    # AWS S3 (for receipt storage)
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "ap-northeast-2"
    S3_BUCKET_NAME: str = "aem-receipts"

    # Notification (Telegram)
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""

    # Upload settings
    MAX_FILE_SIZE_MB: int = 5
    UPLOAD_DIR: str = "/app/uploads"

    # CORS
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:80", "https://your-domain.com"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
