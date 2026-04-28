"""Health check routes."""

from fastapi import APIRouter
from pydantic import BaseModel


router = APIRouter(prefix="/health", tags=["Health"])


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str


@router.get("", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "1.0.0"
    }


@router.get("/ready")
async def readiness_check():
    """Readiness check endpoint."""
    return {"ready": True}


@router.get("/live")
async def liveness_check():
    """Liveness check endpoint."""
    return {"alive": True}