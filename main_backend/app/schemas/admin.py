from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class AuditLogRead(BaseModel):
    id: int
    actor_user_id: Optional[int]
    action: str
    target_entity: str
    entity_id: str
    previous_state_json: Optional[str]
    new_state_json: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AdminConfigurationRead(BaseModel):
    project_name: str
    access_token_expire_minutes: int
    coastal_alert_radius_km: float
