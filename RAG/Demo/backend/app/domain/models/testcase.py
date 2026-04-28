"""Test case domain model."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class TestCase(BaseModel):
    """Test case model."""
    
    id: str = Field(..., description="Test case unique identifier")
    name: str = Field(..., description="Test case name")
    description: Optional[str] = Field(None, description="Test case description")
    endpoint: str = Field(..., description="API endpoint")
    method: str = Field(..., description="HTTP method")
    request_body: Optional[Dict[str, Any]] = Field(None, description="Request body")
    expected_response: Dict[str, Any] = Field(default_factory=dict)
    headers: Dict[str, str] = Field(default_factory=dict)
    params: Dict[str, Any] = Field(default_factory=dict)
    test_type: str = Field(default="functional", description="Test type (functional/edge/negative)")
    tags: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "tc_123",
                "name": "Get Pet by ID",
                "description": "Test getting a pet by valid ID",
                "endpoint": "/pets/{petId}",
                "method": "GET",
                "expected_response": {"status": 200},
                "test_type": "functional",
                "tags": ["pet", "get"]
            }
        }


class TestCaseCreate(BaseModel):
    """Schema for creating a test case."""
    
    name: str
    description: Optional[str] = None
    endpoint: str
    method: str
    request_body: Optional[Dict[str, Any]] = None
    expected_response: Dict[str, Any] = Field(default_factory=dict)
    headers: Dict[str, str] = Field(default_factory=dict)
    params: Dict[str, Any] = Field(default_factory=dict)
    test_type: str = "functional"
    tags: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class TestCaseUpdate(BaseModel):
    """Schema for updating a test case."""
    
    name: Optional[str] = None
    description: Optional[str] = None
    endpoint: Optional[str] = None
    method: Optional[str] = None
    request_body: Optional[Dict[str, Any]] = None
    expected_response: Optional[Dict[str, Any]] = None
    headers: Optional[Dict[str, str]] = None
    params: Optional[Dict[str, Any]] = None
    test_type: Optional[str] = None
    tags: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


class TestCaseGenerationRequest(BaseModel):
    """Request schema for generating test cases."""
    
    query: str = Field(..., description="User query for test case generation")
    source_ids: Optional[List[str]] = Field(None, description="Source IDs to use for context")
    test_types: Optional[List[str]] = Field(default=["functional", "edge", "negative"])
    count: int = Field(default=5, description="Number of test cases to generate")


class TestCaseListResponse(BaseModel):
    """Response schema for test case listing."""
    
    items: List[TestCase]
    total: int
    page: int
    page_size: int