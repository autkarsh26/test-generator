"""Auth service for user authentication."""

from typing import Optional
from datetime import datetime, timedelta

from app.core.exceptions import AuthenticationException, AuthorizationException
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    decode_access_token
)
from app.domain.models.user import (
    User,
    UserCreate,
    UserLogin,
    Token
)
from app.domain.interfaces.auth_repo import AuthRepository
from app.infrastructure.auth.in_memory_auth_repo import auth_repository


class AuthService:
    """Service for handling authentication."""
    
    def __init__(self, auth_repo: Optional[AuthRepository] = None):
        self.auth_repo = auth_repo or auth_repository
    
    async def register(self, user_data: UserCreate) -> User:
        """
        Register a new user.
        
        Args:
            user_data: User registration data
            
        Returns:
            Created user
        """
        if not self.auth_repo:
            raise AuthenticationException("Auth repository not configured")
        
        # Check if user already exists
        existing_user = await self.auth_repo.get_by_email(user_data.email)
        if existing_user:
            raise AuthenticationException("User already exists")
        
        # Hash password
        user_data.password = get_password_hash(user_data.password)
        
        # Create user
        return await self.auth_repo.create(user_data)
    
    async def login(self, login_data: UserLogin) -> Token:
        """
        Authenticate a user.
        
        Args:
            login_data: User login data
            
        Returns:
            Access token
        """
        if not self.auth_repo:
            raise AuthenticationException("Auth repository not configured")
        
        # Verify credentials
        user = await self.auth_repo.verify_password(
            login_data.email,
            login_data.password
        )
        
        if not user:
            raise AuthenticationException("Invalid credentials")
        
        if not user.is_active:
            raise AuthenticationException("User account is disabled")
        
        # Create access token
        access_token = create_access_token(
            data={"sub": user.email, "user_id": user.id}
        )
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=30 * 60  # 30 minutes
        )
    
    async def verify_token(self, token: str) -> User:
        """
        Verify an access token.
        
        Args:
            token: Access token
            
        Returns:
            User from token
        """
        try:
            payload = decode_access_token(token)
            email = payload.get("sub")
            
            if not email:
                raise AuthorizationException("Invalid token")
            
            if not self.auth_repo:
                raise AuthenticationException("Auth repository not configured")
            
            user = await self.auth_repo.get_by_email(email)
            
            if not user:
                raise AuthorizationException("User not found")
            
            return user
        except Exception as e:
            raise AuthorizationException(str(e))
    
    async def refresh_token(self, token: str) -> Token:
        """
        Refresh an access token.
        
        Args:
            token: Current access token
            
        Returns:
            New access token
        """
        user = await self.verify_token(token)
        
        access_token = create_access_token(
            data={"sub": user.email, "user_id": user.id}
        )
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=30 * 60
        )
    
    async def logout(self, token: str) -> bool:
        """
        Log out a user.
        
        Args:
            token: Access token
            
        Returns:
            True if logged out, False otherwise
        """
        # TODO: Implement token blacklisting
        return True