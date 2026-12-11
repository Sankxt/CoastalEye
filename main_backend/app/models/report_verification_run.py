from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Text
from sqlmodel import Field, SQLModel

from app.utils.time import utc_now_naive


class ReportVerificationRun(SQLModel, table=True):
    __tablename__ = "report_verification_runs"

    id: Optional[int] = Field(default=None, primary_key=True)
    report_id: int = Field(foreign_key="hazard_reports.id", index=True)
    requested_by_user_id: Optional[int] = Field(
        default=None,
        foreign_key="users.id",
    )
    attempt: int = Field(default=1)
    status: str = Field(default="PROCESSING", index=True)
    model_name: str = Field(default="CoastalEye rule-based verification")
    model_version: str = Field(default="phase3-v1")
    result_json: Optional[str] = Field(default=None, sa_type=Text)
    error_message: Optional[str] = Field(default=None)
    created_at: datetime = Field(
        default_factory=utc_now_naive,
        sa_type=DateTime(timezone=False),
        index=True,
    )
    completed_at: Optional[datetime] = Field(
        default=None,
        sa_type=DateTime(timezone=False),
    )
