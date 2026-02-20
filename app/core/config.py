from pydantic_settings import BaseSettings
from pydantic import field_validator, Field
from typing import Literal
import secrets


class Settings(BaseSettings):
    # LLM
    LLM_PROVIDER: Literal["ollama", "openai", "anthropic"] = "ollama"
    LLM_MODEL: str = "llama3.1:8b"
    EMBEDDING_PROVIDER: Literal["ollama", "openai"] = "ollama"
    EMBEDDING_MODEL: str = "nomic-embed-text"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    # Database
    DATABASE_URL: str = "sqlite:///./data/app.db"

    # Security
    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    API_KEY_EXPIRY_DAYS: int = 90

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 10
    RATE_LIMIT_PER_HOUR: int = 100

    # RAG
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    TOP_K_RESULTS: int = 3
    CONFIDENCE_THRESHOLD: float = 1.5

    # App
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("OPENAI_API_KEY")
    def validate_openai_key(cls, v, info):
        if info.data.get("LLM_PROVIDER") == "openai" and not v:
            raise ValueError("OPENAI_API_KEY required when LLM_PROVIDER=openai")
        if info.data.get("EMBEDDING_PROVIDER") == "openai" and not v:
            raise ValueError("OPENAI_API_KEY required when EMBEDDING_PROVIDER=openai")
        return v

    @field_validator("ANTHROPIC_API_KEY")
    def validate_anthropic_key(cls, v, info):
        if info.data.get("LLM_PROVIDER") == "anthropic" and not v:
            raise ValueError("ANTHROPIC_API_KEY required when LLM_PROVIDER=anthropic")
        return v

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
