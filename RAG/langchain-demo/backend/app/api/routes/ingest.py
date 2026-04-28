"""Ingestion routes."""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from typing import List, Optional
from pydantic import BaseModel

from app.domain.services.ingestion_service import IngestionService
from app.api.dependencies import get_current_user
from app.domain.models.user import User


router = APIRouter(prefix="/ingest", tags=["Ingestion"])


class IngestRequest(BaseModel):
    """Request model for ingestion."""
    source_path: str
    source_type: str


class IngestResponse(BaseModel):
    """Response model for ingestion."""
    document_id: str
    status: str
    message: str


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def ingest_document(
    request: IngestRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user)
):
    """Ingest a document from a source."""
    ingestion_service = IngestionService()
    
    try:
        result = await ingestion_service.ingest_document(
            request.source_path,
            request.source_type
        )
        
        return {
            "document_id": result["id"],
            "status": result["status"],
            "message": "Document ingestion started"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/batch", status_code=status.HTTP_202_ACCEPTED)
async def ingest_batch(
    source_paths: List[str],
    source_type: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user)
):
    """Ingest multiple documents."""
    ingestion_service = IngestionService()
    
    try:
        results = await ingestion_service.ingest_batch(
            source_paths,
            source_type
        )
        
        return {
            "total": len(results),
            "documents": results
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/status/{document_id}")
async def get_ingestion_status(
    document_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get the status of an ingestion job."""
    ingestion_service = IngestionService()
    
    try:
        status = await ingestion_service.get_ingestion_status(document_id)
        return status
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.delete("/{document_id}")
async def cancel_ingestion(
    document_id: str,
    current_user: User = Depends(get_current_user)
):
    """Cancel an ongoing ingestion."""
    ingestion_service = IngestionService()
    
    try:
        success = await ingestion_service.cancel_ingestion(document_id)
        
        if success:
            return {"message": "Ingestion cancelled successfully"}
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ingestion not found"
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )