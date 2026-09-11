from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from app.utils.time import utc_now

class Notification(SQLModel, table=True):
    __tablename__ = "notifications"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    alert_id: Optional[int] = Field(default=None, foreign_key="alerts.id", index=True)
    
    title: str
    message: str
    channel: str = Field(default="IN_APP") # IN_APP, EMAIL, PUSH, SMS
    is_read: bool = Field(default=False, index=True)
    
    created_at: datetime = Field(default_factory=utc_now, index=True)
