"""
Session + Chat History Manager
───────────────────────────────
In-memory for PoC. For production: Redis or PostgreSQL.

Each session:
  - Tied to a user
  - Expires after SESSION_TTL_MINUTES (20)
  - Holds full chat history for multi-turn context
"""

from __future__ import annotations

import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

from config.settings import settings

logger = logging.getLogger(__name__)

SESSION_TTL = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)


class Session:
    def __init__(self, session_id: str, username: str):
        self.session_id = session_id
        self.username = username
        self.created_at = datetime.utcnow()
        self.last_active = datetime.utcnow()
        self.messages: List[Dict[str, Any]] = []

    def is_expired(self) -> bool:
        return datetime.utcnow() - self.last_active > SESSION_TTL

    def touch(self):
        self.last_active = datetime.utcnow()

    def add_message(self, role: str, content: str, metadata: Optional[Dict] = None):
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {},
        })
        self.touch()

    def get_history(self, last_n: int = 20) -> List[Dict[str, Any]]:
        return self.messages[-last_n:]

    def to_dict(self) -> Dict:
        return {
            "session_id": self.session_id,
            "username": self.username,
            "created_at": self.created_at.isoformat(),
            "last_active": self.last_active.isoformat(),
            "message_count": len(self.messages),
            "messages": self.messages,
            "expires_at": (self.last_active + SESSION_TTL).isoformat(),
        }


class SessionStore:
    def __init__(self):
        self._sessions: Dict[str, Session] = {}

    def create_session(self, username: str) -> Session:
        session_id = str(uuid.uuid4())
        session = Session(session_id=session_id, username=username)
        self._sessions[session_id] = session
        logger.info(f"[SessionStore] Created session {session_id} for {username}")
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        session = self._sessions.get(session_id)
        if session is None:
            return None
        if session.is_expired():
            self.delete_session(session_id)
            logger.info(f"[SessionStore] Session {session_id} expired")
            return None
        return session

    def delete_session(self, session_id: str):
        self._sessions.pop(session_id, None)

    def get_user_sessions(self, username: str) -> List[Session]:
        return [
            s for s in self._sessions.values()
            if s.username == username and not s.is_expired()
        ]

    def cleanup_expired(self):
        expired = [sid for sid, s in self._sessions.items() if s.is_expired()]
        for sid in expired:
            del self._sessions[sid]
        if expired:
            logger.info(f"[SessionStore] Cleaned up {len(expired)} expired sessions")

    def session_count(self) -> int:
        return len(self._sessions)


# Singleton
session_store = SessionStore()
