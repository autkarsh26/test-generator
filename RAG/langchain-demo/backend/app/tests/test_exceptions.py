"""Tests for core exceptions."""

import pytest

from app.core.exceptions import (
    AppException,
    DocumentNotFoundException,
    SourceNotFoundException,
    IngestionException,
    RetrievalException,
    LLMException,
    AuthenticationException,
    AuthorizationException,
    ValidationException,
    RateLimitException
)


class TestAppException:
    """Tests for AppException."""
    
    def test_app_exception_creation(self):
        """Test creating an AppException."""
        exc = AppException("Test error", 500)
        assert exc.message == "Test error"
        assert exc.status_code == 500
    
    def test_app_exception_str(self):
        """Test string representation."""
        exc = AppException("Test error")
        assert str(exc) == "Test error"


class TestDocumentNotFoundException:
    """Tests for DocumentNotFoundException."""
    
    def test_document_not_found(self):
        """Test DocumentNotFoundException."""
        exc = DocumentNotFoundException("doc_123")
        assert "doc_123" in exc.message
        assert exc.status_code == 404


class TestSourceNotFoundException:
    """Tests for SourceNotFoundException."""
    
    def test_source_not_found(self):
        """Test SourceNotFoundException."""
        exc = SourceNotFoundException("source_123")
        assert "source_123" in exc.message
        assert exc.status_code == 404


class TestIngestionException:
    """Tests for IngestionException."""
    
    def test_ingestion_exception(self):
        """Test IngestionException."""
        exc = IngestionException("Failed to load document")
        assert "Ingestion error" in exc.message
        assert exc.status_code == 500


class TestRetrievalException:
    """Tests for RetrievalException."""
    
    def test_retrieval_exception(self):
        """Test RetrievalException."""
        exc = RetrievalException("Failed to retrieve documents")
        assert "Retrieval error" in exc.message
        assert exc.status_code == 500


class TestLLMException:
    """Tests for LLMException."""
    
    def test_llm_exception(self):
        """Test LLMException."""
        exc = LLMException("LLM API error")
        assert "LLM error" in exc.message
        assert exc.status_code == 500


class TestAuthenticationException:
    """Tests for AuthenticationException."""
    
    def test_authentication_exception(self):
        """Test AuthenticationException."""
        exc = AuthenticationException()
        assert exc.status_code == 401
    
    def test_authentication_exception_with_message(self):
        """Test AuthenticationException with custom message."""
        exc = AuthenticationException("Invalid credentials")
        assert "Invalid credentials" in exc.message
        assert exc.status_code == 401


class TestAuthorizationException:
    """Tests for AuthorizationException."""
    
    def test_authorization_exception(self):
        """Test AuthorizationException."""
        exc = AuthorizationException()
        assert exc.status_code == 403


class TestValidationException:
    """Tests for ValidationException."""
    
    def test_validation_exception(self):
        """Test ValidationException."""
        exc = ValidationException("Invalid input")
        assert "Validation error" in exc.message
        assert exc.status_code == 422


class TestRateLimitException:
    """Tests for RateLimitException."""
    
    def test_rate_limit_exception(self):
        """Test RateLimitException."""
        exc = RateLimitException()
        assert exc.status_code == 429