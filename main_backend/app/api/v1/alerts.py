from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_session
from app.services.alert_service import AlertService
from app.schemas.alert import AlertCreate, AlertRead
from app.models.user import User
from app.models.role import UserRole
from app.api.deps import get_current_user, require_roles
from app.repositories.alert_repository import AlertRepository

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


@router.get(
    "/management",
    response_model=List[AlertRead],
    dependencies=[
        Depends(
            require_roles(
                [
                    UserRole.ADMIN,
                    UserRole.AUTHORITY,
                    UserRole.SUPER_ADMIN,
                ]
            )
        )
    ],
)
async def list_alerts_for_operations(
    session: AsyncSession = Depends(get_session),
):
    """List active alerts for authenticated operational roles."""
    return await AlertRepository(session).get_active_alerts()

@router.get("/active", response_model=List[AlertRead])
async def list_active_alerts(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """Retrieve active alerts eligible for the authenticated user's location."""
    if current_user.id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user ID is unavailable",
        )
    service = AlertService(session)
    return await service.get_active_alerts_for_user(current_user.id)

@router.get("/nearby", response_model=List[AlertRead])
async def get_nearby_alerts(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """Get active alerts near the authenticated user's saved location."""
    if current_user.id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user ID is unavailable",
        )
    service = AlertService(session)
    return await service.get_active_alerts_for_user(current_user.id)
