"""FastAPI Application - API QA Copilot"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings
from app.config.logging import setup_logging
from app.api.routes.auth import router as auth_router
# from app.routes.chat import router as chat_router  # Use new LangGraph chat
from app.api.routes.ingest import router as ingest_router
from app.api.routes.export import router as export_router
from app.api.routes.admin import router as admin_router
from app.api.routes.health import router as health_router
from fastapi import HTTPException
from pydantic import BaseModel
from dataclasses import asdict

from app.langgraph.agent_workflow import run_workflow

from app.api.routes.chat import router as chat_router


# Setup logging
setup_logging("INFO")

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered API documentation and test case generation"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
# app.include_router(chat_router, prefix="/api")
app.include_router(chat_router)
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(ingest_router)
app.include_router(export_router)
app.include_router(admin_router)


from typing import List

class GenerateTestsRequest(BaseModel):
    user_query: str
    swagger_files: List[str] = []
    chroma_persist: str = "backend/data/chroma_demo"


@app.post('/api/generate-tests')
def generate_tests(payload: GenerateTestsRequest):
    """Generate API tests using the LangGraph workflow.

    Payload fields:
    - `user_query`: natural language request (may include path)
    - `swagger_files`: list of file paths or URLs to Swagger/OpenAPI specs
    - `chroma_persist`: path to persist Chroma DB
    """
    try:
        state = run_workflow(payload.user_query, payload.swagger_files, payload.chroma_persist)
        # dataclass -> dict
        return asdict(state)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
def home():
    """Home endpoint."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running"
    }

@app.get("/api/v1/")
def api_root():
    """API root endpoint."""
    return {
        "message": "API QA Copilot API v1",
        "docs": "/docs",
        "redoc": "/redoc"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


