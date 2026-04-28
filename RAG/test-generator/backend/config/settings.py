from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "TestGen AI"
    DEBUG: bool = False
    SECRET_KEY: str = "super-secret-key-change-in-production-32chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 20  # Session = 20 mins

    # OpenAI
    OPENAI_API_KEY: str = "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"
    CHROMA_OPENAI_API_KEY: str = "ck-DdZAQTCLbbjFeWo3ehcb35ubdWZ1aZQDpTqqGxrJzAQJ"
    OPENAI_MODEL: str = "gpt-4o"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    # ChromaDB
    CHROMA_PERSIST_DIR: str = "./chroma_store"
    CHROMA_HOST: Optional[str] = None
    CHROMA_PORT: Optional[int] = None

    # Redis (for session/chat history)
    REDIS_URL: str = "redis://localhost:6379"

    # Source configs
    SWAGGER_CHUNK_SIZE: int = 800
    SWAGGER_CHUNK_OVERLAP: int = 100

    # RAG
    TOP_K_RETRIEVAL: int = 8
    RERANK_TOP_K: int = 4

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
