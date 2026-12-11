from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
from datetime import datetime
from app.models.role import UserRole

class UserRead(BaseModel):
    id: int
    uuid: str
    email: EmailStr
    full_name: Optional[str] = None
    role: UserRole
    is_active: bool
    phone_number: Optional[str] = None
    trust_score: float
    coins: int
    total_reports: int
    verified_reports: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone_number: Optional[str] = None

class UserRoleUpdate(BaseModel):
    role: UserRole

    @field_validator("role")
    @classmethod
    def validate_assignable_role(cls, value: UserRole) -> UserRole:
        if value in {UserRole.FISHERMAN, UserRole.VOLUNTEER}:
            raise ValueError(
                "FISHERMAN and VOLUNTEER are legacy roles and cannot be newly assigned."
            )
        return value


class UserStatusUpdate(BaseModel):
    is_active: bool
