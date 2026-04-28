# Chat Routes - Interactive Multi-turn Conversations (ChatGPT-like)

import sys
import os

# Add backend to path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
sys.path.insert(0, BACKEND_DIR)

from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

from app.langgraph.interactive_workflow import (
    run_interactive_chat,
    get_conversation,
    list_conversations,
    delete_conversation
)
from app.langgraph.session_manager import session_manager

router = APIRouter()


# Request/Response Models
class ChatRequest(BaseModel):
    message: str
    include_context: bool = True


class TestCaseResponse(BaseModel):
    name: str
    description: str
    endpoint: str
    method: str
    parameters: Dict[str, Any]
    expected_status: int
    request_body: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    session_id: str
    message: str
    test_cases: List[TestCaseResponse]
    sources: int
    analysis: Dict[str, Any]
    conversation_turn: int


class CreateSessionResponse(BaseModel):
    session_id: str
    message: str


class ConversationHistoryResponse(BaseModel):
    session_id: str
    history: List[Dict[str, Any]]
    stats: Dict[str, Any]


# ==================== Chat Endpoints ====================

@router.post("/chat", response_model=ChatResponse)
def chat(
    req: ChatRequest,
    x_session_id: Optional[str] = Header(None, alias="X-Session-ID")
):
    """
    Interactive chat endpoint with session support.
    
    Features:
    - Multi-turn conversations with history
    - Session-based context preservation
    - Multi-agent analysis for quality
    - Self-correction for hallucination prevention
    
    Headers:
    - X-Session-ID: Optional session ID for continuing conversation
      (creates new session if not provided)
    """
    
    try:
        # Run interactive chat with session
        result = run_interactive_chat(x_session_id, req.message)
        
        # Get session stats
        stats = result.get("session_stats", {})
        
        # Build test cases
        test_cases = []
        for tc in result.get("test_cases", []):
            test_cases.append(TestCaseResponse(
                name=tc.get("name", ""),
                description=tc.get("description", ""),
                endpoint=tc.get("endpoint", ""),
                method=tc.get("method", "GET"),
                parameters=tc.get("parameters", {}),
                expected_status=tc.get("expected_status", 200),
                request_body=tc.get("request_body")
            ))
        
        return ChatResponse(
            session_id=result["session_id"],
            message=result["response"],
            test_cases=test_cases,
            sources=result.get("sources", 0),
            analysis=result.get("analysis", {}),
            conversation_turn=stats.get("message_count", 0) // 2
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")


@router.post("/chat/new-session", response_model=CreateSessionResponse)
def create_new_session():
    """Create a new conversation session"""
    session_id = session_manager.create_session()
    return CreateSessionResponse(
        session_id=session_id,
        message="New conversation session created"
    )


@router.get("/chat/sessions", response_model=List[Dict[str, Any]])
def list_sessions():
    """List all active conversation sessions"""
    return list_conversations()


@router.get("/chat/session/{session_id}", response_model=ConversationHistoryResponse)
def get_session_history(session_id: str):
    """Get full conversation history for a session"""
    try:
        result = get_conversation(session_id)
        return ConversationHistoryResponse(
            session_id=result["session_id"],
            history=result["history"],
            stats=result["stats"]
        )
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Session not found: {str(e)}")


@router.delete("/chat/session/{session_id}")
def delete_session(session_id: str):
    """Delete a conversation session"""
    success = delete_conversation(session_id)
    if success:
        return {"message": "Session deleted successfully"}
    raise HTTPException(status_code=404, detail="Session not found")


# ==================== Context Endpoints ====================

@router.get("/chat/session/{session_id}/context")
def get_session_context(session_id: str):
    """Get accumulated context for a session"""
    context = session_manager.get_context(session_id)
    if not context:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {
        "session_id": session_id,
        "retrieved_docs_count": len(context.retrieved_docs),
        "test_cases_count": len(context.generated_test_cases),
        "analyzed_topics": context.analyzed_topics,
        "user_preferences": context.user_preferences
    }


@router.post("/chat/session/{session_id}/feedback")
def submit_feedback(
    session_id: str,
    feedback: Dict[str, Any]
):
    """Submit feedback for a conversation to improve future responses"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Store user preferences based on feedback
    session_manager.update_context(
        session_id,
        user_preferences={
            "last_feedback": feedback,
            "feedback_timestamp": __import__("time").time()
        }
    )
    
    return {"message": "Feedback recorded"}


# ==================== Health & Info ====================

@router.get("/health")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "workflow": "interactive_langgraph",
        "features": [
            "multi-turn conversations",
            "session history",
            "multi-agent analysis",
            "self-correction",
            "hallucination detection"
        ]
    }

