"""Custom exceptions for the application."""


class AppException(Exception):
    """Base application exception."""
    
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class DocumentNotFoundException(AppException):
    """Raised when a document is not found."""
    
    def __init__(self, document_id: str):
        super().__init__(f"Document not found: {document_id}", 404)


class SourceNotFoundException(AppException):
    """Raised when a source is not found."""
    
    def __init__(self, source_id: str):
        super().__init__(f"Source not found: {source_id}", 404)


class IngestionException(AppException):
    """Raised when document ingestion fails."""
    
    def __init__(self, message: str):
        super().__init__(f"Ingestion error: {message}", 500)


class RetrievalException(AppException):
    """Raised when document retrieval fails."""
    
    def __init__(self, message: str):
        super().__init__(f"Retrieval error: {message}", 500)


class LLMException(AppException):
    """Raised when LLM interaction fails."""
    
    def __init__(self, message: str):
        super().__init__(f"LLM error: {message}", 500)


class AuthenticationException(AppException):
    """Raised when authentication fails."""
    
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, 401)


class AuthorizationException(AppException):
    """Raised when authorization fails."""
    
    def __init__(self, message: str = "Not authorized"):
        super().__init__(message, 403)


class ValidationException(AppException):
    """Raised when validation fails."""
    
    def __init__(self, message: str):
        super().__init__(f"Validation error: {message}", 422)


class RateLimitException(AppException):
    """Raised when rate limit is exceeded."""
    
    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(message, 429)