from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Exam Question Server"
    environment: str = "development"
    port: int = 8000

    database_url: str = Field(default="", alias="DATABASE_URL")

    # LLM provider (non-Gemini by default)
    llm_provider: str = "openrouter"
    openrouter_api_key: str = Field(default="", alias="OPENROUTER_API_KEY")
    openrouter_model: str = "openai/gpt-4o-mini"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    request_timeout_seconds: int = 60
    max_generate_count: int = 100

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()

