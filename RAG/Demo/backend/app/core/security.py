"""Security utilities for authentication and authorization."""

from datetime import datetime, timedelta
from typing import Optional
import jwt
from passlib.context import CryptContext

from app.config.secrets import secrets


# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=secrets.jwt_access_token_expire_minutes)
    
    to_encode.update({"exp": expire})
    
    encoded_jwt = jwt.encode(
        to_encode,
        secrets.jwt_secret_key,
        algorithm=secrets.jwt_algorithm
    )
    
    return encoded_jwt


def decode_access_token(token: str) -> dict:
    """Decode and verify a JWT access token."""
    try:
        payload = jwt.decode(
            token,
            secrets.jwt_secret_key,
            algorithms=[secrets.jwt_algorithm]
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise Exception("Token has expired")
    except jwt.JWTError:
        raise Exception("Invalid token")


def create_password_reset_token(email: str) -> str:
    """Create a password reset token."""
    return create_access_token({"sub": email, "type": "password_reset"})


def verify_password_reset_token(token: str) -> Optional[str]:
    """Verify a password reset token and return the email."""
    try:
        payload = decode_access_token(token)
        if payload.get("type") == "password_reset":
            return payload.get("sub")
        return None
    except Exception:
        return None