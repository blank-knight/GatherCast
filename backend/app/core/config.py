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

    # AI — legacy key (still supported for backward compatibility)
    anthropic_api_key: str = ""

    # AI — unified provider config
    # ai_provider: "anthropic" | "openai"  (openai = any OpenAI-compatible API)
    ai_provider: str = "anthropic"
    # Base URL for OpenAI-compatible APIs, e.g. "https://api.deepseek.com/v1"
    ai_base_url: str = ""
    # API key for non-Anthropic providers; falls back to ANTHROPIC_API_KEY if empty
    ai_api_key: str = ""
    # Model overrides (leave empty to use provider defaults)
    ai_summary_model: str = ""
    ai_assist_model: str = ""

    # Security
    secret_key: str = "change-me-in-production"

    # App
    environment: str = "development"
    log_level: str = "INFO"

    # RSSHub — self-hosted RSS bridge for platforms without native RSS
    # In Docker Compose: http://rsshub:1200  |  Local dev: http://localhost:1200
    rsshub_url: str = "http://localhost:1200"

    # Frontend
    next_public_api_url: str = "http://localhost:8000"


settings = Settings()
