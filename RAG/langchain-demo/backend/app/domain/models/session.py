"""Session domain model."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class Session(BaseModel):
    """Chat session model."""
    
    id: str = Field(..., description="Session unique identifier")
    user_id: str = Field(..., description="User who owns this session")
    title: str = Field(..., description="Session title")
    description: Optional[str] = Field(None, description="Session description")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = Field(default=True)
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "session_123",
                "user_id": "user_123",
                "title": "API Testing Session",
                "description": "Session for testing petstore API",
                "is_active": True
            }
        }


class Message(BaseModel):
    """Chat message model."""
    
    id: str = Field(..., description="Message unique identifier")
    session_id: str = Field(..., description="Parent session ID")
    role: str = Field(..., description="Message role (user/assistant/system)")
    content: str = Field(..., description="Message content")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "msg_123",
                "session_id": "session_123",
                "role": "user",
                "content": "Generate test cases for the /pets endpoint",
                "metadata": {}
            }
        }


class SessionCreate(BaseModel):
    """Schema for creating a session."""
    
    title: str
    description: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SessionUpdate(BaseModel):
    """Schema for updating a session."""
    
    title: Optional[str] = None
    description: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class MessageCreate(BaseModel):
    """Schema for creating a message."""
    
    role: str
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SessionListResponse(BaseModel):
    """Response schema for session listing."""
    
    items: List[Session]
    total: int
    page: int
    page_size: int