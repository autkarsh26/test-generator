"""Session service for chat session management."""

from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid

from app.domain.models.session import (
    Session,
    SessionCreate,
    SessionUpdate,
    Message,
    MessageCreate
)


class SessionService:
    """Service for handling chat sessions."""
    
    def __init__(self):
        self.sessions = {}
        self.messages = {}
    
    async def create_session(
        self,
        user_id: str,
        session_data: SessionCreate
    ) -> Session:
        """
        Create a new chat session.
        
        Args:
            user_id: User ID
            session_data: Session creation data
            
        Returns:
            Created session
        """
        session = Session(
            id=f"session_{uuid.uuid4().hex[:8]}",
            user_id=user_id,
            title=session_data.title,
            description=session_data.description,
            metadata=session_data.metadata
        )
        
        self.sessions[session.id] = session
        return session
    
    async def get_session(self, session_id: str) -> Optional[Session]:
        """
        Get a session by ID.
        
        Args:
            session_id: Session ID
            
        Returns:
            Session if found, None otherwise
        """
        return self.sessions.get(session_id)
    
    async def get_user_sessions(
        self,
        user_id: str,
        page: int = 1,
        page_size: int = 20
    ) -> List[Session]:
        """
        Get all sessions for a user.
        
        Args:
            user_id: User ID
            page: Page number
            page_size: Page size
            
        Returns:
            List of sessions
        """
        user_sessions = [
            s for s in self.sessions.values()
            if s.user_id == user_id and s.is_active
        ]
        
        start = (page - 1) * page_size
        end = start + page_size
        
        return user_sessions[start:end]
    
    async def update_session(
        self,
        session_id: str,
        session_data: SessionUpdate
    ) -> Optional[Session]:
        """
        Update a session.
        
        Args:
            session_id: Session ID
            session_data: Update data
            
        Returns:
            Updated session if found, None otherwise
        """
        session = self.sessions.get(session_id)
        
        if not session:
            return None
        
        if session_data.title is not None:
            session.title = session_data.title
        if session_data.description is not None:
            session.description = session_data.description
        if session_data.metadata is not None:
            session.metadata = session_data.metadata
        if session_data.is_active is not None:
            session.is_active = session_data.is_active
        
        session.updated_at = datetime.utcnow()
        
        return session
    
    async def delete_session(self, session_id: str) -> bool:
        """
        Delete a session.
        
        Args:
            session_id: Session ID
            
        Returns:
            True if deleted, False otherwise
        """
        session = self.sessions.get(session_id)
        
        if not session:
            return False
        
        session.is_active = False
        session.updated_at = datetime.utcnow()
        
        return True
    
    async def add_message(
        self,
        session_id: str,
        message_data: MessageCreate
    ) -> Message:
        """
        Add a message to a session.
        
        Args:
            session_id: Session ID
            message_data: Message data
            
        Returns:
            Created message
        """
        message = Message(
            id=f"msg_{uuid.uuid4().hex[:8]}",
            session_id=session_id,
            role=message_data.role,
            content=message_data.content,
            metadata=message_data.metadata
        )
        
        if session_id not in self.messages:
            self.messages[session_id] = []
        
        self.messages[session_id].append(message)
        
        return message
    
    async def get_session_messages(
        self,
        session_id: str
    ) -> List[Message]:
        """
        Get all messages for a session.
        
        Args:
            session_id: Session ID
            
        Returns:
            List of messages
        """
        return self.messages.get(session_id, [])