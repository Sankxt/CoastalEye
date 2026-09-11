from pydantic import BaseModel, EmailStr
from typing import Optional
from app.models.role import UserRole

class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: Optional[UserRole] = UserRole.CITIZEN
    phone_number: Optional[str] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: int
    email: str
    role: UserRole

class RefreshTokenRequest(BaseModel):
    refresh_token: str
