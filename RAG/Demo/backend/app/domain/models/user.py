"""User domain model."""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, EmailStr

from app.core.enums import UserRole


class User(BaseModel):
    """User model."""
    
    id: str = Field(..., description="User unique identifier")
    email: EmailStr = Field(..., description="User email address")
    username: str = Field(..., description="Username")
    full_name: Optional[str] = Field(None, description="User full name")
    hashed_password: Optional[str] = Field(None, description="Hashed password")
    role: UserRole = Field(default=UserRole.USER)
    is_active: bool = Field(default=True)
    is_verified: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "user_123",
                "email": "user@example.com",
                "username": "johndoe",
                "full_name": "John Doe",
                "role": "user",
                "is_active": True,
                "is_verified": True
            }
        }


class UserCreate(BaseModel):
    """Schema for creating a user."""
    
    email: EmailStr
    username: str
    full_name: Optional[str] = None
    password: str = Field(..., min_length=8)
    role: UserRole = Field(default=UserRole.USER)


class UserUpdate(BaseModel):
    """Schema for updating a user."""
    
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    password: Optional[str] = Field(None, min_length=8)
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class UserLogin(BaseModel):
    """Schema for user login."""
    
    email: EmailStr
    password: str


class Token(BaseModel):
    """Token response schema."""
    
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    refresh_token: Optional[str] = None


class UserListResponse(BaseModel):
    """Response schema for user listing."""
    
    items: List[User]
    total: int
    page: int
    page_size: int