
import uuid
from typing import Optional
from datetime import datetime
from sqlalchemy import DateTime

from sqlmodel import SQLModel, Field

from app.models.role import UserRole
from app.utils.time import utc_now_naive


class UserBase(SQLModel):
    uuid: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        unique=True,
        index=True
    )

    email: str = Field(unique=True, index=True)

    full_name: Optional[str] = None

    role: UserRole = Field(default=UserRole.CITIZEN)

    is_active: bool = Field(default=True)

    # Email verification status
    is_email_verified: bool = Field(default=False)

    phone_number: Optional[str] = None

    trust_score: float = Field(
        default=50.0,
        description="Reputation score between 0.0 and 100.0"
    )

    coins: int = Field(
        default=0,
        description="Reward coins earned by user for reporting verified hazards"
    )

    total_reports: int = Field(default=0)

    verified_reports: int = Field(default=0)


class User(UserBase, table=True):
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)

    hashed_password: str

    created_at: datetime = Field(
        default_factory=utc_now_naive,
        sa_type=DateTime(timezone=False),
    )
    updated_at: datetime = Field(
        default_factory=utc_now_naive,
        sa_type=DateTime(timezone=False),
    )
