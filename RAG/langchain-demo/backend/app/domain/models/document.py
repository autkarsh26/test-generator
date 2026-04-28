"""Document domain model."""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

from app.core.enums import DocumentSource, DocumentStatus


class Document(BaseModel):
    """Document model."""
    
    id: str = Field(..., description="Document unique identifier")
    title: str = Field(..., description="Document title")
    content: str = Field(..., description="Document content")
    source: DocumentSource = Field(..., description="Document source type")
    source_id: Optional[str] = Field(None, description="External source identifier")
    status: DocumentStatus = Field(default=DocumentStatus.PENDING)
    metadata: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = Field(None, description="User who created the document")
    tags: List[str] = Field(default_factory=list)
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "doc_123",
                "title": "API Documentation",
                "content": "Full document content...",
                "source": "swagger",
                "source_id": "petstore",
                "status": "completed",
                "metadata": {"version": "1.0.0"},
                "tags": ["api", "documentation"]
            }
        }


class DocumentChunk(BaseModel):
    """Document chunk model for vector storage."""
    
    id: str = Field(..., description="Chunk unique identifier")
    document_id: str = Field(..., description="Parent document ID")
    content: str = Field(..., description="Chunk content")
    chunk_index: int = Field(..., description="Chunk position in document")
    metadata: dict = Field(default_factory=dict)
    embedding: Optional[List[float]] = Field(None, description="Vector embedding")


class DocumentCreate(BaseModel):
    """Schema for creating a document."""
    
    title: str
    content: str
    source: DocumentSource
    source_id: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list)


class DocumentUpdate(BaseModel):
    """Schema for updating a document."""
    
    title: Optional[str] = None
    content: Optional[str] = None
    metadata: Optional[dict] = None
    tags: Optional[List[str]] = None
    status: Optional[DocumentStatus] = None


class DocumentListResponse(BaseModel):
    """Response schema for document listing."""
    
    items: List[Document]
    total: int
    page: int
    page_size: int