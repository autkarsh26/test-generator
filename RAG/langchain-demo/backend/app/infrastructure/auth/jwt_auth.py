"""JWT authentication."""

from datetime import datetime, timedelta
from typing import Optional
import jwt

from app.config.secrets import secrets


class JWTAuth:
    """JWT authentication handler."""
    
    def __init__(self):
        self.secret_key = secrets.jwt_secret_key
        self.algorithm = secrets.jwt_algorithm
        self.access_token_expire_minutes = secrets.jwt_access_token_expire_minutes
    
    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Create a JWT access token."""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        
        to_encode.update({"exp": expire, "iat": datetime.utcnow()})
        
        encoded_jwt = jwt.encode(
            to_encode,
            self.secret_key,
            algorithm=self.algorithm
        )
        
        return encoded_jwt
    
    def create_refresh_token(self, data: dict) -> str:
        """Create a JWT refresh token."""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=7)
        to_encode.update({"exp": expire, "iat": datetime.utcnow(), "type": "refresh"})
        
        encoded_jwt = jwt.encode(
            to_encode,
            self.secret_key,
            algorithm=self.algorithm
        )
        
        return encoded_jwt
    
    def decode_token(self, token: str) -> dict:
        """Decode and verify a JWT token."""
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm]
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise Exception("Token has expired")
        except jwt.JWTError:
            raise Exception("Invalid token")
    
    def verify_token(self, token: str) -> bool:
        """Verify if a token is valid."""
        try:
            self.decode_token(token)
            return True
        except Exception:
            return False


# Global JWT auth instance
jwt_auth = JWTAuth()