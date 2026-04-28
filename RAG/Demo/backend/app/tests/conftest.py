"""Test configuration and fixtures."""

import pytest
from typing import Generator

from app.config.settings import settings
from app.config.secrets import secrets


@pytest.fixture
def test_settings():
    """Provide test settings."""
    return settings


@pytest.fixture
def test_secrets():
    """Provide test secrets."""
    return secrets


@pytest.fixture
def sample_document():
    """Provide a sample document."""
    return {
        "id": "test_doc_1",
        "title": "Test Document",
        "content": "This is a test document content.",
        "source_type": "txt",
        "metadata": {"test": True}
    }


@pytest.fixture
def sample_documents():
    """Provide multiple sample documents."""
    return [
        {
            "id": "test_doc_1",
            "title": "Test Document 1",
            "content": "Content for test document 1",
            "source_type": "txt"
        },
        {
            "id": "test_doc_2",
            "title": "Test Document 2",
            "content": "Content for test document 2",
            "source_type": "txt"
        }
    ]


@pytest.fixture
def sample_query():
    """Provide a sample query."""
    return "Generate test cases for the /pets endpoint"


@pytest.fixture
def sample_context():
    """Provide sample context for testing."""
    return """
    Endpoint: GET /pets/{petId}
    Description: Returns a pet by ID
    Parameters:
      - petId: Path parameter (required)
    Responses:
      - 200: Successful response
      - 404: Pet not found
    """