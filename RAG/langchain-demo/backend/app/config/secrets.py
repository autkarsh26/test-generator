"""Secrets management."""

from pydantic_settings import BaseSettings
from typing import Optional
import os


class Secrets(BaseSettings):
    """Application secrets."""
    
    # Database
    database_url: Optional[str] = None
    
    # LLM providers
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    google_api_key: Optional[str] = None
    
    # Vector stores
    pinecone_api_key: Optional[str] = None
    pinecone_environment: Optional[str] = None
    weaviate_api_key: Optional[str] = None
    
    # Auth
    jwt_secret_key: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        file_path = os.path.join(os.path.dirname(__file__), "..", "..", ".env")


secrets = Secrets()