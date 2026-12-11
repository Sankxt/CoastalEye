from typing import Optional
from datetime import datetime
from sqlalchemy import DateTime
from sqlmodel import SQLModel, Field
from app.utils.time import utc_now_naive

class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    actor_user_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    action: str = Field(index=True) # e.g. "VERIFY_REPORT", "REJECT_REPORT", "BROADCAST_ALERT", "UPDATE_ROLE"
    target_entity: str # e.g. "HazardReport", "User", "Alert"
    entity_id: str
    
    previous_state_json: Optional[str] = None
    new_state_json: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    
    created_at: datetime = Field(
        default_factory=utc_now_naive,
        index=True,
        sa_type=DateTime(timezone=False),
    )
