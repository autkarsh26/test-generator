from datetime import timedelta
from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer

from models.schemas import LoginRequest, TokenResponse
from utils.auth import authenticate_user, create_access_token, decode_token
from utils.session import session_store
from config.settings import settings

router = APIRouter(prefix="/auth", tags=["auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    user = authenticate_user(request.username, request.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Token expiry: 20 min normally, 7 days if remember_me
    expire_minutes = (
        60 * 24 * 7 if request.remember_me
        else settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    token = create_access_token(
        data={"sub": user["username"]},
        expires_delta=timedelta(minutes=expire_minutes),
    )

    return TokenResponse(
        access_token=token,
        expires_in=expire_minutes * 60,
        username=user["display_name"],
    )


@router.post("/logout")
async def logout(token: str = Depends(oauth2_scheme)):
    payload = decode_token(token)
    if payload:
        username = payload["username"]
        # Clean up any active sessions for this user
        sessions = session_store.get_user_sessions(username)
        for s in sessions:
            session_store.delete_session(s.session_id)
    return {"message": "Logged out successfully"}


@router.get("/me")
async def get_current_user(token: str = Depends(oauth2_scheme)):
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return {"username": payload["username"]}


def require_auth(token: str = Depends(oauth2_scheme)):
    payload = decode_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    return payload
