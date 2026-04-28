import asyncio
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
import json

from models.schemas import ChatRequest, ChatResponse, AgentStep
from api.auth import require_auth
from utils.session import session_store
from agents.graph import run_agent_pipeline

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/session")
async def create_session(auth=Depends(require_auth)):
    """Create a new chat session."""
    username = auth["username"]
    session = session_store.create_session(username)
    return {
        "session_id": session.session_id,
        "created_at": session.created_at.isoformat(),
        "expires_in_minutes": 20,
    }


@router.get("/session/{session_id}")
async def get_session(session_id: str, auth=Depends(require_auth)):
    session = session_store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found or expired")
    if session.username != auth["username"]:
        raise HTTPException(status_code=403, detail="Access denied")
    return session.to_dict()


@router.delete("/session/{session_id}")
async def delete_session(session_id: str, auth=Depends(require_auth)):
    session = session_store.get_session(session_id)
    if session and session.username == auth["username"]:
        session_store.delete_session(session_id)
    return {"message": "Session deleted"}


@router.post("/message", response_model=ChatResponse)
async def send_message(request: ChatRequest, auth=Depends(require_auth)):
    """Send a message and get AI response."""
    # Validate session
    session = session_store.get_session(request.session_id)
    if not session:
        raise HTTPException(
            status_code=404,
            detail="Session not found or expired. Please start a new session."
        )
    if session.username != auth["username"]:
        raise HTTPException(status_code=403, detail="Access denied")

    # Add user message to history
    session.add_message("user", request.message)

    # Get history for context
    history = session.get_history(last_n=20)
    # Exclude the message we just added (last item) for the pipeline
    context_history = history[:-1]

    # Run multi-agent pipeline
    result = await run_agent_pipeline(
        user_query=request.message,
        session_id=request.session_id,
        chat_history=context_history,
    )

    # Store assistant response
    session.add_message(
        "assistant",
        result["message"],
        metadata={
            "test_cases_count": len(result.get("test_cases") or []),
            "sources_count": len(result.get("sources") or []),
        }
    )

    return ChatResponse(
        session_id=request.session_id,
        message=result["message"],
        agent_trace=[AgentStep(**step) for step in result.get("agent_trace", [])],
        sources=result.get("sources", []),
        clarification_needed=result.get("clarification_needed", False),
        clarification_question=result.get("clarification_question"),
        test_cases=result.get("test_cases"),
    )


@router.get("/sessions")
async def list_sessions(auth=Depends(require_auth)):
    """List all active sessions for current user."""
    sessions = session_store.get_user_sessions(auth["username"])
    return {
        "sessions": [
            {
                "session_id": s.session_id,
                "created_at": s.created_at.isoformat(),
                "last_active": s.last_active.isoformat(),
                "message_count": len(s.messages),
            }
            for s in sessions
        ]
    }
