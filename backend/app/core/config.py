"""All settings come from environment variables (or backend/.env). Nothing is hardcoded."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://tracker:tracker@localhost:5432/tracker"
    jwt_secret: str  # no default on purpose: must come from the environment
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    log_level: str = "INFO"
    dev_auth: bool = False  # X-Dev-User header fallback, local development only
    cors_origins: str = "http://localhost:5173"
    # 1: create missing tables at startup (quick local start). 0: schema comes from Alembic only
    # (`alembic upgrade head`); use 0 for shared databases, Docker and AWS.
    auto_create_tables: bool = True


settings = Settings()
