# """Authentication routes."""

# from fastapi import APIRouter, Depends, HTTPException, status
# from fastapi.security import OAuth2PasswordRequestForm

# from app.domain.models.user import User, UserCreate, UserLogin, Token
# from app.domain.services.auth_service import AuthService
# from app.api.dependencies import get_current_user


# router = APIRouter(prefix="/auth", tags=["Authentication"])


# @router.post("/register", response_model=User, status_code=status.HTTP_201_CREATED)
# async def register(user_data: UserCreate):
#     """Register a new user."""
#     auth_service = AuthService()
#     try:
#         return await auth_service.register(user_data)
#     except Exception as e:
#         raise HTTPException(
#             status_code=status.HTTP_400_BAD_REQUEST,
#             detail=str(e)
#         )


# @router.post("/login", response_model=Token)
# async def login(form_data: OAuth2PasswordRequestForm = Depends()):
#     """Authenticate a user."""
#     auth_service = AuthService()
#     try:
#         return await auth_service.login(
#             UserLogin(email=form_data.username, password=form_data.password)
#         )
#     except Exception as e:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Incorrect username or password",
#             headers={"WWW-Authenticate": "Bearer"}
#         )


# @router.get("/me", response_model=User)
# async def get_me(current_user: User = Depends(get_current_user)):
#     """Get current user information."""
#     return current_user


# @router.post("/refresh", response_model=Token)
# async def refresh_token(current_user: User = Depends(get_current_user)):
#     """Refresh access token."""
#     auth_service = AuthService()
#     try:
#         # TODO: Implement proper token refresh
#         return await auth_service.refresh_token("")
#     except Exception as e:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail=str(e)
#         )


# @router.post("/logout")
# async def logout(current_user: User = Depends(get_current_user)):
#     """Log out the current user."""
#     return {"message": "Successfully logged out"}


from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
router = APIRouter(prefix="/auth", tags=["Auth"])

fake_users = []

class RegisterRequest(BaseModel):
    email: str
    username: str
    full_name: str
    password: str
    role: str = "user"

class LoginRequest(BaseModel):
    username: str
    password: str

@router.post("/register")
def register(req: RegisterRequest):
    for user in fake_users:
        if user["username"] == req.username:
            raise HTTPException(status_code=400, detail="Username already exists")

    fake_users.append(req.dict())

    return {
        "message": "User registered successfully",
        "user": req.username
    }

@router.post("/login")
def login(req: LoginRequest):
    for user in fake_users:
        if user["username"] == req.username and user["password"] == req.password:
            return {
                "access_token": "demo-token",
                "token_type": "bearer"
            }

    raise HTTPException(status_code=401, detail="Invalid credentials")