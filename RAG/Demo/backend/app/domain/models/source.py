"""Source domain model."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from app.core.enums import DocumentSource


class Source(BaseModel):
    """Data source model."""
    
    id: str = Field(..., description="Source unique identifier")
    name: str = Field(..., description="Source name")
    type: DocumentSource = Field(..., description="Source type")
    base_url: Optional[str] = Field(None, description="Source base URL")
    config: Dict[str, Any] = Field(default_factory=dict)
    credentials: Optional[Dict[str, str]] = Field(None, description="Source credentials")
    is_active: bool = Field(default=True)
    last_sync: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "source_123",
                "name": "Petstore API",
                "type": "swagger",
                "base_url": "https://petstore.swagger.io/v2",
                "config": {"version": "2.0"},
                "is_active": True
            }
        }


class SourceCreate(BaseModel):
    """Schema for creating a source."""
    
    name: str
    type: DocumentSource
    base_url: Optional[str] = None
    config: Dict[str, Any] = Field(default_factory=dict)
    credentials: Optional[Dict[str, str]] = None


class SourceUpdate(BaseModel):
    """Schema for updating a source."""
    
    name: Optional[str] = None
    base_url: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    credentials: Optional[Dict[str, str]] = None
    is_active: Optional[bool] = None


class SourceListResponse(BaseModel):
    """Response schema for source listing."""
    
    items: List[Source]
    total: int
    page: int
    page_size: int