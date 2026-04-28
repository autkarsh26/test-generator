"""In-memory auth repository for development/testing."""

from typing import Optional, Dict
import uuid

from app.domain.interfaces.auth_repo import AuthRepository
from app.domain.models.user import User, UserCreate, UserUpdate
from app.core.security import verify_password, get_password_hash


class InMemoryAuthRepository(AuthRepository):
    """In-memory implementation of AuthRepository for development."""
    
    def __init__(self):
        self._users: Dict[str, User] = {}
        self._email_index: Dict[str, str] = {}  # email -> user_id
    
    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        user_id = self._email_index.get(email.lower())
        if user_id:
            return self._users.get(user_id)
        return None
    
    def get_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        return self._users.get(user_id)
    
    def create(self, user_data: UserCreate) -> User:
        """Create a new user."""
        user_id = str(uuid.uuid4())
        user = User(
            id=user_id,
            email=user_data.email,
            username=user_data.username,
            hashed_password=user_data.password,  # Already hashed by service
            is_active=True
        )
        self._users[user_id] = user
        self._email_index[email.lower()] = user_id
        return user
    
    def update(self, user_id: str, user_data: UserUpdate) -> Optional[User]:
        """Update a user."""
        existing = self._users.get(user_id)
        if not existing:
            return None
        
        update_data = user_data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if value is not None:
                setattr(existing, key, value)
        
        return existing
    
    def verify_password(self, email: str, password: str) -> Optional[User]:
        """Verify user credentials."""
        user = self.get_by_email(email)
        if user and verify_password(password, user.hashed_password):
            return user
        return None
    
    def delete(self, user_id: str) -> bool:
        """Delete a user."""
        user = self._users.get(user_id)
        if user:
            del self._email_index[email.lower()]
            del self._users[user_id]
            return True
        return False


# Global instance
auth_repository = InMemoryAuthRepository()