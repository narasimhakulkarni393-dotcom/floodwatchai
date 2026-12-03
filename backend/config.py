"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_db_url() -> str:
    if os.environ.get("VERCEL"):
        return "sqlite:////tmp/floodwatch_dev.db"
    return "sqlite:///./floodwatch_dev.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "FloodWatch Karnataka"
    environment: str = "development"
    site_url: str = "http://localhost:8000"
    google_site_verification: str = ""
    secret_key: str = "dev-secret-key-change-in-production"
    allowed_origins: str = "http://localhost:8000,http://127.0.0.1:8000"

    database_url: str = _default_db_url()

    firebase_project_id: str = ""
    firebase_credentials_path: str = ""

    email_provider: str = "smtp"
    email_from: str = "alerts@floodwatch-karnataka.example.org"
    email_from_name: str = "FloodWatch Karnataka"
    sendgrid_api_key: str = ""
    aws_region: str = "ap-south-1"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""

    model_path: str = "model/artifacts/flood_model.joblib"
    enable_lstm: bool = False
    threshold_medium: float = 0.40
    threshold_high: float = 0.70
    hysteresis_clear: float = 0.60
    default_cooldown_hours: int = 6
    open_meteo_cache_seconds: int = 900

    # Configurable emergency helplines
    helpline_national: str = "112"
    helpline_state_disaster: str = "1070"
    helpline_district_control: str = "1077"
    helpline_ndrf: str = "011-24363260"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
