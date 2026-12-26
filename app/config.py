"""
Centralized settings, loaded from environment variables (or a local .env file).
Demo credentials and secret key have insecure defaults on purpose -- this is a
portfolio project, not a production deployment; override them via env vars
before deploying anywhere real.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    db_path: str = "data/warehouse.duckdb"

    secret_key: str = "dev-secret-change-me"
    access_token_expire_minutes: int = 60
    jwt_algorithm: str = "HS256"

    demo_username: str = "admin"
    demo_password: str = "admin123"

    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-haiku-5-5"


settings = Settings()
