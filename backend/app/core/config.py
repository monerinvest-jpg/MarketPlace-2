"""
Core configuration using pydantic-settings v2.
All settings are loaded from environment variables / .env file.
"""
from typing import Any, List, Optional, Union
from pydantic import AnyHttpUrl, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Application
    APP_ENV: str = "development"
    SECRET_KEY: str = "changeme"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    ALGORITHM: str = "HS256"
    PROJECT_NAME: str = "Marketplace API"
    API_V1_STR: str = "/api/v1"

    # Database
    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "marketplace"
    MYSQL_PASSWORD: str = "marketplace_password"
    MYSQL_DB: str = "marketplace"
    DATABASE_URL: str = "mysql+asyncmy://marketplace:marketplace_password@localhost:3306/marketplace"

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # YooKassa
    YOOKASSA_SHOP_ID: str = ""
    YOOKASSA_SECRET_KEY: str = ""
    YOOKASSA_RETURN_URL: str = "http://localhost:3000/payment/return"

    # CDEK
    CDEK_CLIENT_ID: str = ""
    CDEK_CLIENT_SECRET: str = ""
    CDEK_API_URL: str = "https://api.edu.cdek.ru/v2"

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            import json
            return json.loads(v)
        return v

    # Default admin credentials (used only for initial seed)
    FIRST_SUPERUSER_EMAIL: str = "admin@marketplace.com"
    FIRST_SUPERUSER_PASSWORD: str = "admin123"
    FIRST_SUPERUSER_NAME: str = "Super Admin"

    # File uploads
    UPLOAD_DIR: str = "/app/uploads"
    MAX_UPLOAD_SIZE_MB: int = 10

    @property
    def is_development(self) -> bool:
        return self.APP_ENV == "development"


settings = Settings()
