"""
Auth utilities
─────────────
Simple credential store (in-memory for PoC).
In production: replace with a DB user table.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict
import hashlib
import hmac

from jose import JWTError, jwt
from passlib.context import CryptContext

from config.settings import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── Demo users (replace with DB in production) ────────────────────────────────
# passwords: admin123, test123
USERS_DB: Dict[str, Dict] = {
    "admin": {
        "username": "admin",
        "hashed_password": pwd_context.hash("admin123"),
        "display_name": "Admin User",
        "role": "admin",
    },
    "tester": {
        "username": "tester",
        "hashed_password": pwd_context.hash("test123"),
        "display_name": "QA Tester",
        "role": "tester",
    },
    "demo": {
        "username": "demo",
        "hashed_password": pwd_context.hash("demo123"),
        "display_name": "Demo User",
        "role": "viewer",
    },
}


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def get_user(username: str) -> Optional[Dict]:
    return USERS_DB.get(username)


def authenticate_user(username: str, password: str) -> Optional[Dict]:
    user = get_user(username)
    if not user:
        return None
    if not verify_password(password, user["hashed_password"]):
        return None
    return user


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> Optional[Dict]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            return None
        return {"username": username, "exp": payload.get("exp")}
    except JWTError:
        return None
