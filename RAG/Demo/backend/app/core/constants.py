"""Constants used throughout the application."""

# API constants
API_VERSION = "1.0.0"
API_TITLE = "API QA Copilot"
API_DESCRIPTION = "AI-powered API documentation and test case generation"

# Pagination defaults
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

# Document processing
DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200
MAX_CHUNK_SIZE = 2000

# Retrieval
DEFAULT_TOP_K = 5
MAX_TOP_K = 20
SIMILARITY_THRESHOLD = 0.7

# LLM defaults
DEFAULT_TEMPERATURE = 0.7
DEFAULT_MAX_TOKENS = 2000
MAX_TOKENS = 4000

# Rate limiting
DEFAULT_RATE_LIMIT = 100
DEFAULT_RATE_LIMIT_WINDOW = 60  # seconds

# File size limits (in bytes)
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
MAX_BATCH_SIZE = 50

# Cache settings
CACHE_TTL = 3600  # 1 hour
CACHE_MAX_SIZE = 1000

# Auth settings
PASSWORD_MIN_LENGTH = 8
TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

# Supported file extensions
SUPPORTED_DOCUMENT_EXTENSIONS = [
    ".pdf",
    ".docx",
    ".doc",
    ".txt",
    ".md",
    ".json",
    ".yaml",
    ".yml",
]

# Swagger/OpenAPI specific
SWAGGER_TAG = "swagger"
OPENAPI_TAG = "openapi"

# Error messages
ERROR_DOCUMENT_NOT_FOUND = "Document not found"
ERROR_SOURCE_NOT_FOUND = "Source not found"
ERROR_INVALID_FILE = "Invalid file format"
ERROR_FILE_TOO_LARGE = "File size exceeds limit"
ERROR_PROCESSING_FAILED = "Document processing failed"