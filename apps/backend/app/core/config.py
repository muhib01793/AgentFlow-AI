"""Application configuration loaded from environment variables."""

import re
from functools import lru_cache
from typing import List, Optional
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
OBSOLETE_GEMINI_MODELS = frozenset(
    {
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-1.5-flash",
        "gemini-1.5-pro",
    }
)
_MODEL_NAME_RE = re.compile(r"^[a-zA-Z0-9._:/-]+$")


def normalize_gemini_model(model_name: Optional[str], default_model: str = DEFAULT_GEMINI_MODEL) -> str:
    """Normalize and validate a Gemini generation model identifier."""
    if not model_name:
        return default_model
    cleaned = model_name.split("#", 1)[0].strip()
    if not cleaned:
        return default_model
    if cleaned.lower() in OBSOLETE_GEMINI_MODELS:
        return default_model
    if not _MODEL_NAME_RE.match(cleaned):
        raise ValueError(f"Invalid Gemini model identifier: '{cleaned}'")
    return cleaned


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    APP_NAME: str = "AgentFlow AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_PORT: int = 8000
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # Security & JWT
    JWT_SECRET: str = "dev-insecure-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/agentflow.db"
    DATABASE_URL_SYNC: str = "sqlite:///./data/agentflow.db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # ChromaDB
    CHROMA_URL: str = ""
    CHROMA_PERSIST_DIR: str = "./data/chroma"

    # AI Providers
    DEFAULT_LLM_PROVIDER: str = "gemini"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = DEFAULT_GEMINI_MODEL
    GEMINI_EMBEDDING_MODEL: str = "models/text-embedding-004"
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    @field_validator("GEMINI_MODEL", mode="before")
    @classmethod
    def _validate_gemini_model(cls, v: Optional[str]) -> str:
        return normalize_gemini_model(v, DEFAULT_GEMINI_MODEL)

    # Tools
    TAVILY_API_KEY: str = ""

    # Storage & Limits
    UPLOAD_DIR: str = "./data/uploads"
    REPORTS_DIR: str = "./data/reports"
    MAX_UPLOAD_SIZE_MB: int = 20
    MAX_WORKFLOW_STEPS: int = 25
    TOOL_EXECUTION_TIMEOUT_SECONDS: int = 30

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
