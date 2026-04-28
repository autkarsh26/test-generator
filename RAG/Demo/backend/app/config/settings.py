# """Application settings and configuration."""

# from pydantic_settings import BaseSettings
# from typing import Optional


# class Settings(BaseSettings):
#     """Application settings."""
    
#     # App settings
#     app_name: str = "API QA Copilot"
#     app_version: str = "1.0.0"
#     debug: bool = False
    
#     # API settings
#     api_prefix: str = "/api/v1"
    
#     # CORS settings
#     cors_origins: list[str] = ["http://localhost:5173"]
    
#     # Database settings
#     database_url: Optional[str] = None
    
#     # Vector store settings
#     vector_store_type: str = "chroma"
#     chroma_persist_directory: str = "./vectorstore/chroma_db"
    
#     # LLM settings
#     llm_provider: str = "ollama"
#     openai_model: str = "gpt-4"
#     ollama_model: str = "llama3"
#     embedding_provider: str = "local"
#     embedding_model: str = "all-MiniLM-L6-v2"
    
#     # Embedding settings
#     embedding_provider: str = "local"
#     embedding_model: str = "all-MiniLM-L6-v2"
    
#     class Config:
#         env_file = ".env"
#         case_sensitive = False


# settings = Settings()

"""Application settings and configuration."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):

    # App
    app_name: str = "API QA Copilot"
    app_version: str = "1.0.0"
    debug: bool = True

    # API
    api_prefix: str = "/api"

    # CORS
    cors_origins: list[str] = ["http://localhost:5173"]

    # DB
    database_url: Optional[str] = None

    # Vector Store
    vector_store_type: str = "chroma"
    chroma_persist_directory: str = "./vectorstore/chroma_db"

    # Embeddings
    embedding_provider: str = "local"
    embedding_model: str = "all-MiniLM-L6-v2"

    # LLM
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"

    # OpenAI optional future use
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4"

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()