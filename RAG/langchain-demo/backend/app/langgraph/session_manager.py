"""Session Manager - Handles conversation history and session state"""

import uuid
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
import json


@dataclass
class Message:
    """Single message in a conversation"""
    role: str  # "user" | "assistant" | "system"
    content: str
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ConversationContext:
    """Context accumulated during a conversation session"""
    retrieved_docs: List[Dict[str, Any]] = field(default_factory=list)
    analyzed_topics: List[str] = field(default_factory=list)
    generated_test_cases: List[Dict[str, Any]] = field(default_factory=list)
    user_preferences: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Session:
    """User session with conversation history"""
    session_id: str
    created_at: float
    last_active: float
    messages: List[Message] = field(default_factory=list)
    context: ConversationContext = field(default_factory=ConversationContext)
    metadata: Dict[str, Any] = field(default_factory=dict)


class SessionManager:
    """
    Manages conversation sessions with history.
    Similar to ChatGPT's conversation tracking.
    """
    
    def __init__(self, max_sessions: int = 100, max_messages_per_session: int = 50):
        self.sessions: Dict[str, Session] = {}
        self.max_sessions = max_sessions
        self.max_messages_per_session = max_messages_per_session
        self._cleanup_old_sessions()
    
    def create_session(self, user_id: Optional[str] = None) -> str:
        """Create a new conversation session"""
        session_id = str(uuid.uuid4())
        
        self.sessions[session_id] = Session(
            session_id=session_id,
            created_at=time.time(),
            last_active=time.time(),
            messages=[],
            context=ConversationContext(),
            metadata={"user_id": user_id, "title": "New Conversation"}
        )
        
        # Cleanup old sessions if needed
        self._cleanup_old_sessions()
        
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Session]:
        """Get an existing session"""
        session = self.sessions.get(session_id)
        if session:
            session.last_active = time.time()
        return session
    
    def add_message(self, session_id: str, role: str, content: str, 
                    metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Add a message to the session history"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        message = Message(
            role=role,
            content=content,
            metadata=metadata or {}
        )
        session.messages.append(message)
        
        # Limit message history
        if len(session.messages) > self.max_messages_per_session:
            # Keep first system message and last N messages
            system_msgs = [m for m in session.messages if m.role == "system"]
            other_msgs = [m for m in session.messages if m.role != "system"]
            session.messages = system_msgs + other_msgs[-self.max_messages_per_session+len(system_msgs):]
        
        session.last_active = time.time()
        return True
    
    def get_conversation_history(self, session_id: str, 
                                 last_n: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get conversation history for context"""
        session = self.sessions.get(session_id)
        if not session:
            return []
        
        messages = session.messages
        if last_n:
            messages = messages[-last_n:]
        
        return [
            {
                "role": m.role,
                "content": m.content,
                "timestamp": m.timestamp
            }
            for m in messages
        ]
    
    def update_context(self, session_id: str, 
                      retrieved_docs: Optional[List[Dict[str, Any]]] = None,
                      analyzed_topics: Optional[List[str]] = None,
                      generated_test_cases: Optional[List[Dict[str, Any]]] = None,
                      user_preferences: Optional[Dict[str, Any]] = None) -> bool:
        """Update session context with RAG results"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        if retrieved_docs is not None:
            session.context.retrieved_docs = retrieved_docs
        
        if analyzed_topics is not None:
            session.context.analyzed_topics = analyzed_topics
        
        if generated_test_cases is not None:
            session.context.generated_test_cases = generated_test_cases
        
        if user_preferences is not None:
            session.context.user_preferences.update(user_preferences)
        
        session.last_active = time.time()
        return True
    
    def get_context(self, session_id: str) -> Optional[ConversationContext]:
        """Get accumulated context for a session"""
        session = self.sessions.get(session_id)
        return session.context if session else None
    
    def update_title(self, session_id: str, title: str) -> bool:
        """Update session title based on first user message"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        session.metadata["title"] = title[:50]  # Limit title length
        return True
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            return True
        return False
    
    def list_sessions(self) -> List[Dict[str, Any]]:
        """List all active sessions"""
        return [
            {
                "session_id": s.session_id,
                "title": s.metadata.get("title", "New Conversation"),
                "created_at": s.created_at,
                "last_active": s.last_active,
                "message_count": len(s.messages)
            }
            for s in self.sessions.values()
        ]
    
    def _cleanup_old_sessions(self):
        """Remove oldest sessions if over limit"""
        if len(self.sessions) > self.max_sessions:
            # Sort by last active time
            sorted_sessions = sorted(
                self.sessions.items(),
                key=lambda x: x[1].last_active
            )
            
            # Remove oldest sessions
            to_remove = len(self.sessions) - self.max_sessions
            for session_id, _ in sorted_sessions[:to_remove]:
                del self.sessions[session_id]
    
    def get_session_stats(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get statistics for a session"""
        session = self.sessions.get(session_id)
        if not session:
            return None
        
        return {
            "session_id": session.session_id,
            "message_count": len(session.messages),
            "user_messages": len([m for m in session.messages if m.role == "user"]),
            "assistant_messages": len([m for m in session.messages if m.role == "assistant"]),
            "retrieved_docs_count": len(session.context.retrieved_docs),
            "test_cases_generated": len(session.context.generated_test_cases),
            "created_at": session.created_at,
            "last_active": session.last_active
        }


# Singleton instance
session_manager = SessionManager()