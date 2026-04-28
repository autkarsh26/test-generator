"""Admin routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from pydantic import BaseModel

from app.api.dependencies import get_current_user
from app.domain.models.user import User


router = APIRouter(prefix="/admin", tags=["Admin"])


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "1.0.0"
    }


@router.get("/stats")
async def get_stats(current_user: User = Depends(get_current_user)):
    """Get system statistics."""
    # TODO: Implement actual stats
    return {
        "documents": 0,
        "sessions": 0,
        "users": 0,
        "sources": 0
    }


@router.get("/sources")
async def list_sources(current_user: User = Depends(get_current_user)):
    """List all configured sources."""
    # TODO: Implement actual source listing
    return {"items": []}


@router.post("/reindex")
async def trigger_reindex(current_user: User = Depends(get_current_user)):
    """Trigger a full reindex."""
    # TODO: Implement reindex trigger
    return {"message": "Reindex triggered"}


@router.post("/sync")
async def trigger_sync(current_user: User = Depends(get_current_user)):
    """Trigger a full sync from external sources."""
    # TODO: Implement sync trigger
    return {"message": "Sync triggered"}