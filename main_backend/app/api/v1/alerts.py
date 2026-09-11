from fastapi import APIRouter, Depends, Query, status
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_session
from app.services.alert_service import AlertService
from app.schemas.alert import AlertCreate, AlertRead
from app.models.user import User
from app.models.role import UserRole
from app.api.deps import get_current_user, require_roles

router = APIRouter(prefix="/alerts", tags=["Emergency Alerts"])

@router.post("/", response_model=AlertRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles([UserRole.AUTHORITY, UserRole.ADMIN, UserRole.SUPER_ADMIN]))])
async def broadcast_emergency_alert(
    alert_in: AlertCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """Issue and broadcast an emergency alert to target region (Authority Only)."""
    service = AlertService(session)
    return await service.issue_alert(current_user.id, alert_in)

@router.get("/active", response_model=List[AlertRead])
async def list_active_alerts(
    session: AsyncSession = Depends(get_session)
):
    """Retrieve all currently active emergency alerts."""
    service = AlertService(session)
    return await service.get_active_alerts()

@router.get("/nearby", response_model=List[AlertRead])
async def get_nearby_alerts(
    latitude: float = Query(..., ge=-90.0, le=90.0),
    longitude: float = Query(..., ge=-180.0, le=180.0),
    session: AsyncSession = Depends(get_session)
):
    """Get active alerts affecting specified coordinates."""
    service = AlertService(session)
    return await service.get_alerts_near(latitude, longitude)
