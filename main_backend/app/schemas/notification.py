from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class NotificationRead(BaseModel):
    id: int
    user_id: int
    alert_id: Optional[int]
    title: str
    message: str
    channel: str
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True

class NotificationCreate(BaseModel):
    user_id: int
    title: str
    message: str
    alert_id: Optional[int] = None
    channel: str = "IN_APP"
