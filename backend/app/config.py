"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://salesclub:password@localhost:5432/salesclub_intel"

    # AI APIs
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    ai_primary_provider: str = "anthropic"
    ai_model_anthropic: str = "claude-sonnet-5"
    ai_model_openai: str = "gpt-4o"

    # Email
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    email_from_name: str = "Sales Club Intelligence"
    email_from_address: str = "felipe@feldens.com"

    # Auth
    secret_key: str = "change-this-secret-key"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # SerpApi (for Digital Trends reports)
    serpapi_api_key: str = ""

    # App
    app_url: str = "http://localhost:8000"
    reports_storage_path: str = "./data/reports"
    log_level: str = "INFO"

    # Cost tracking (USD per 1M tokens)
    cost_anthropic_input: float = 3.00
    cost_anthropic_output: float = 15.00
    cost_openai_input: float = 2.50
    cost_openai_output: float = 10.00
    monthly_hosting_cost: float = 50.00

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
