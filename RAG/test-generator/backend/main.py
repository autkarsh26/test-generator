"""
TestGen AI — FastAPI Application Entry Point
"""
from dotenv import load_dotenv
import os
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"), override=True)

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from config.settings import settings
from api import auth_router, chat_router, ingest_router
from utils.session import session_store

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


# ── Background session cleanup ────────────────────────────────────────────────

async def session_cleanup_task():
    """Periodically clean up expired sessions."""
    while True:
        await asyncio.sleep(300)  # every 5 minutes
        session_store.cleanup_expired()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 TestGen AI starting up...")
    cleanup_task = asyncio.create_task(session_cleanup_task())
    yield
    cleanup_task.cancel()
    logger.info("TestGen AI shutting down...")


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="TestGen AI",
    description="Multi-Agent API Test Case Generator with RAG",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow frontend dev server + production
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")
app.include_router(ingest_router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "active_sessions": session_store.session_count(),
    }


@app.get("/")
async def root():
    return {
        "app": "TestGen AI",
        "version": "1.0.0",
        "docs": "/docs",
    }
