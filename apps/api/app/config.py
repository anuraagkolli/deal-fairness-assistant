# apps/api/app/config.py
from pydantic import BaseModel
from functools import lru_cache
import os

class Settings(BaseModel):
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))
    api_key: str | None = os.getenv("API_KEY")
    # LLM settings
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

@lru_cache
def get_settings() -> Settings:
    return Settings()
