"""Configuration settings for the backend."""
from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    use_docker: bool = True
    max_enforcement_iterations: int = 10
    
    class Config:
        env_file = "../.env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
