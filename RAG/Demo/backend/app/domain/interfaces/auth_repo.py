"""Auth repository interface for user authentication."""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any

from app.domain.models.user import User, UserCreate, UserUpdate


class AuthRepository(ABC):
    """Abstract base class for authentication repositories."""
    
    @abstractmethod
    def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email.
        
        Args:
            email: User email
            
        Returns:
            User if found, None otherwise
        """
        pass
    
    @abstractmethod
    def get_by_id(self, user_id: str) -> Optional[User]:
        """
        Get user by ID.
        
        Args:
            user_id: User ID
            
        Returns:
            User if found, None otherwise
        """
        pass
    
    @abstractmethod
    def create(self, user_data: UserCreate) -> User:
        """
        Create a new user.
        
        Args:
            user_data: User creation data
            
        Returns:
            Created user
        """
        pass
    
    @abstractmethod
    def update(self, user_id: str, user_data: UserUpdate) -> Optional[User]:
        """
        Update a user.
        
        Args:
            user_id: User ID
            user_data: User update data
            
        Returns:
            Updated user if found, None otherwise
        """
        pass
    
    @abstractmethod
    def delete(self, user_id: str) -> bool:
        """
        Delete a user.
        
        Args:
            user_id: User ID
            
        Returns:
            True if deleted, False otherwise
        """
        pass
    
    @abstractmethod
    def verify_password(self, email: str, password: str) -> Optional[User]:
        """
        Verify user credentials.
        
        Args:
            email: User email
            password: User password
            
        Returns:
            User if verified, None otherwise
        """
        pass


class UserAuthRepository(AuthRepository):
    """Interface for user authentication repositories."""
    
    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        raise NotImplementedError
    
    def get_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        raise NotImplementedError
    
    def create(self, user_data: UserCreate) -> User:
        """Create a new user."""
        raise NotImplementedError
    
    def update(self, user_id: str, user_data: UserUpdate) -> Optional[User]:
        """Update a user."""
        raise NotImplementedError
    
    def delete(self, user_id: str) -> bool:
        """Delete a user."""
        raise NotImplementedError
    
    def verify_password(self, email: str, password: str) -> Optional[User]:
        """Verify user credentials."""
        raise NotImplementedError