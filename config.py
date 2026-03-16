"""
Application configuration using pydantic-settings.
Reads environment variables from .env file.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """App-level settings loaded from environment."""

    # OpenRouter API key — required
    openrouter_api_key: str

    # OpenRouter base URL
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    # OSS model to use via OpenRouter
    model_name: str = "mistralai/mistral-7b-instruct:free"

    # LLM temperature — low for deterministic structured output
    temperature: float = 0.2

    # Max tokens for LLM response
    max_tokens: int = 2048

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Singleton settings instance
settings = Settings()
