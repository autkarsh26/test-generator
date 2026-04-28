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