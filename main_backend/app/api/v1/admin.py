from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.core.config import get_settings
from app.core.database import get_session
from app.models.role import UserRole
from app.repositories.audit_repository import AuditRepository
from app.schemas.admin import AdminConfigurationRead, AuditLogRead

router = APIRouter(
    prefix="/admin",
    tags=["Super Admin"],
    dependencies=[Depends(require_roles([UserRole.SUPER_ADMIN]))],
)


@router.get(
    "/audit-logs",
    response_model=list[AuditLogRead],
)
async def get_audit_logs(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
):
    """Return paginated audit history for Super Admins."""
    return await AuditRepository(session).get_logs(
        limit=limit,
        skip=skip,
    )


@router.get(
    "/configuration",
    response_model=AdminConfigurationRead,
)
async def get_admin_configuration():
    """Return safe operational settings, excluding credentials and secrets."""
    settings = get_settings()
    return AdminConfigurationRead(
        project_name=settings.PROJECT_NAME,
        access_token_expire_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        coastal_alert_radius_km=settings.COASTAL_ALERT_RADIUS_KM,
    )
