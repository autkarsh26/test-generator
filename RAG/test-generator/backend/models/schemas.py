from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# ── Auth ──────────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str
    remember_me: bool = False


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    username: str


# ── Chat ──────────────────────────────────────────────────────────────────────

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ChatMessage(BaseModel):
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = None


class ChatRequest(BaseModel):
    session_id: str
    message: str


class AgentStep(BaseModel):
    agent: str
    status: str
    detail: Optional[str] = None


class ChatResponse(BaseModel):
    session_id: str
    message: str
    agent_trace: List[AgentStep] = []
    sources: List[Dict[str, Any]] = []
    clarification_needed: bool = False
    clarification_question: Optional[str] = None
    test_cases: Optional[List[Dict[str, Any]]] = None


class SessionHistory(BaseModel):
    session_id: str
    messages: List[ChatMessage]
    created_at: datetime
    last_active: datetime


# ── RAG Ingest ────────────────────────────────────────────────────────────────

class IngestRequest(BaseModel):
    source_type: str  # swagger | confluence | jira | pdf | docs | txt
    source_url: Optional[str] = None
    source_content: Optional[str] = None  # raw content for upload
    source_name: str = "unnamed"


class IngestResponse(BaseModel):
    success: bool
    chunks_added: int
    source_name: str
    message: str


# ── Test Case ────────────────────────────────────────────────────────────────

class TestCaseType(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    EDGE = "edge"
    SECURITY = "security"
    PERFORMANCE = "performance"
    CONTRACT = "contract"


class TestCase(BaseModel):
    id: str
    title: str
    type: TestCaseType
    endpoint: str
    method: str
    description: str
    preconditions: List[str] = []
    request: Dict[str, Any]
    expected_response: Dict[str, Any]
    assertions: List[str] = []
    tags: List[str] = []
