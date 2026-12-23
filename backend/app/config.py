"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    """Central configuration for the Intelligent Patient Registration Agent."""

    model_config = SettingsConfigDict(
        env_file=str(_BACKEND_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Intelligent Patient Registration Agent"
    app_env: str = "development"
    debug: bool = False

    # MySQL primary database connection (override with DATABASE_URL env var)
    database_url: str = Field(
        default="mysql+pymysql://root:password@localhost:3306/healthcare_db?charset=utf8mb4"
    )
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = "password"
    mysql_database: str = "healthcare_db"

    # Security / JWT
    jwt_secret_key: str = "dev-only-change-in-production-use-256-bit-secret-key"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Duplicate detection thresholds (percentage 0-100)
    duplicate_review_threshold: float = 65.0
    duplicate_high_risk_threshold: float = 82.0

    # Optional external LLM enhancement
    openai_api_key: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
