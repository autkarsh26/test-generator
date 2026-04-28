import json
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from typing import Optional

from models.schemas import IngestRequest, IngestResponse
from api.auth import require_auth
from rag.swagger_pipeline import swagger_rag

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("/swagger", response_model=IngestResponse)
async def ingest_swagger(
    file: Optional[UploadFile] = File(None),
    source_name: str = Form("swagger-spec"),
    auth=Depends(require_auth),
):
    """Upload and ingest a Swagger/OpenAPI spec file."""
    if file is None:
        raise HTTPException(status_code=400, detail="No file provided")

    content = await file.read()
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be UTF-8 encoded")

    try:
        chunks = swagger_rag.ingest(text, source_name=source_name)
        return IngestResponse(
            success=True,
            chunks_added=chunks,
            source_name=source_name,
            message=f"Successfully ingested '{source_name}' — {chunks} endpoint chunks indexed.",
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


@router.post("/swagger/url", response_model=IngestResponse)
async def ingest_swagger_url(
    request: IngestRequest,
    auth=Depends(require_auth),
):
    """Ingest a Swagger spec from a URL."""
    import httpx
    if not request.source_url:
        raise HTTPException(status_code=400, detail="source_url required")

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(request.source_url)
            resp.raise_for_status()
            content = resp.text
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch URL: {str(e)}")

    try:
        chunks = swagger_rag.ingest(content, source_name=request.source_name)
        return IngestResponse(
            success=True,
            chunks_added=chunks,
            source_name=request.source_name,
            message=f"Ingested from URL — {chunks} endpoint chunks indexed.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sources")
async def list_sources(auth=Depends(require_auth)):
    """List all ingested API sources."""
    sources = swagger_rag.retriever.get_all_sources()
    return {"sources": sources, "count": len(sources)}


@router.delete("/swagger/{source_name}")
async def delete_source(source_name: str, auth=Depends(require_auth)):
    """Remove a swagger source from the knowledge base."""
    swagger_rag.embedder.delete_source(source_name)
    return {"message": f"Source '{source_name}' removed from knowledge base"}
