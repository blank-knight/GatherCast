from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    database_url: str = "postgresql+asyncpg://gathercast:gathercast@localhost:5432/gathercast"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # AI
    anthropic_api_key: str = ""

    # Security
    secret_key: str = "change-me-in-production"

    # App
    environment: str = "development"
    log_level: str = "INFO"

    # Frontend
    next_public_api_url: str = "http://localhost:8000"


settings = Settings()
