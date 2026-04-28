"""Tests for core enums."""

import pytest

from app.core.enums import (
    DocumentSource,
    DocumentStatus,
    UserRole,
    LLMProvider,
    EmbeddingProvider,
    VectorStoreType,
    RetrievalMethod,
    ChunkingStrategy
)


class TestDocumentSource:
    """Tests for DocumentSource enum."""
    
    def test_document_source_values(self):
        """Test DocumentSource values."""
        assert DocumentSource.SWAGGER.value == "swagger"
        assert DocumentSource.JIRA.value == "jira"
        assert DocumentSource.CONFLUENCE.value == "confluence"
        assert DocumentSource.POSTMAN.value == "postman"
        assert DocumentSource.CURL.value == "curl"
        assert DocumentSource.PDF.value == "pdf"
        assert DocumentSource.DOCX.value == "docx"
        assert DocumentSource.TXT.value == "txt"


class TestDocumentStatus:
    """Tests for DocumentStatus enum."""
    
    def test_document_status_values(self):
        """Test DocumentStatus values."""
        assert DocumentStatus.PENDING.value == "pending"
        assert DocumentStatus.PROCESSING.value == "processing"
        assert DocumentStatus.COMPLETED.value == "completed"
        assert DocumentStatus.FAILED.value == "failed"


class TestUserRole:
    """Tests for UserRole enum."""
    
    def test_user_role_values(self):
        """Test UserRole values."""
        assert UserRole.ADMIN.value == "admin"
        assert UserRole.USER.value == "user"
        assert UserRole.GUEST.value == "guest"


class TestLLMProvider:
    """Tests for LLMProvider enum."""
    
    def test_llm_provider_values(self):
        """Test LLMProvider values."""
        assert LLMProvider.OPENAI.value == "openai"
        assert LLMProvider.ANTHROPIC.value == "anthropic"
        assert LLMProvider.GEMINI.value == "gemini"
        assert LLMProvider.OLLAMA.value == "ollama"
        assert LLMProvider.INTERNAL.value == "internal"


class TestEmbeddingProvider:
    """Tests for EmbeddingProvider enum."""
    
    def test_embedding_provider_values(self):
        """Test EmbeddingProvider values."""
        assert EmbeddingProvider.OPENAI.value == "openai"
        assert EmbeddingProvider.BGE.value == "bge"
        assert EmbeddingProvider.E5.value == "e5"
        assert EmbeddingProvider.INSTRUCTOR.value == "instructor"


class TestVectorStoreType:
    """Tests for VectorStoreType enum."""
    
    def test_vector_store_type_values(self):
        """Test VectorStoreType values."""
        assert VectorStoreType.CHROMA.value == "chroma"
        assert VectorStoreType.FAISS.value == "faiss"
        assert VectorStoreType.PINECONE.value == "pinecone"
        assert VectorStoreType.WEAVIATE.value == "weaviate"
        assert VectorStoreType.PGVECTOR.value == "pgvector"


class TestRetrievalMethod:
    """Tests for RetrievalMethod enum."""
    
    def test_retrieval_method_values(self):
        """Test RetrievalMethod values."""
        assert RetrievalMethod.COSINE.value == "cosine"
        assert RetrievalMethod.HYBRID.value == "hybrid"
        assert RetrievalMethod.BM25.value == "bm25"
        assert RetrievalMethod.RERANK.value == "rerank"


class TestChunkingStrategy:
    """Tests for ChunkingStrategy enum."""
    
    def test_chunking_strategy_values(self):
        """Test ChunkingStrategy values."""
        assert ChunkingStrategy.RECURSIVE.value == "recursive"
        assert ChunkingStrategy.SEMANTIC.value == "semantic"
        assert ChunkingStrategy.TOKEN.value == "token"