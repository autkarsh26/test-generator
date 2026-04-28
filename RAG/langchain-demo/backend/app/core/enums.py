"""Enumerations used throughout the application."""

from enum import Enum


class DocumentSource(str, Enum):
    """Supported document sources."""
    
    SWAGGER = "swagger"
    JIRA = "jira"
    CONFLUENCE = "confluence"
    POSTMAN = "postman"
    CURL = "curl"
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"


class DocumentStatus(str, Enum):
    """Document processing status."""
    
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class UserRole(str, Enum):
    """User roles."""
    
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"


class LLMProvider(str, Enum):
    """Supported LLM providers."""
    
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    OLLAMA = "ollama"
    INTERNAL = "internal"


class EmbeddingProvider(str, Enum):
    """Supported embedding providers."""
    
    OPENAI = "openai"
    BGE = "bge"
    E5 = "e5"
    INSTRUCTOR = "instructor"


class VectorStoreType(str, Enum):
    """Supported vector store types."""
    
    CHROMA = "chroma"
    FAISS = "faiss"
    PINECONE = "pinecone"
    WEAVIATE = "weaviate"
    PGVECTOR = "pgvector"


class RetrievalMethod(str, Enum):
    """Retrieval methods."""
    
    COSINE = "cosine"
    HYBRID = "hybrid"
    BM25 = "bm25"
    RERANK = "rerank"


class ChunkingStrategy(str, Enum):
    """Text chunking strategies."""
    
    RECURSIVE = "recursive"
    SEMANTIC = "semantic"
    TOKEN = "token"