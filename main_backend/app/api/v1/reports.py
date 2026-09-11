from fastapi import APIRouter, Depends, UploadFile, File, Form, status
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
import os
import aiofiles
from app.core.database import get_session
from app.services.report_service import ReportService
from app.schemas.report import ReportCreate, ReportRead, ReportVerificationUpdate
from app.models.user import User
from app.models.role import UserRole, HazardType, SeverityLevel, ReportStatus
from app.api.deps import get_current_user, require_roles

router = APIRouter(prefix="/reports", tags=["Hazard Reports"])

UPLOAD_DIR = "uploads/reports"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/", response_model=ReportRead, status_code=status.HTTP_201_CREATED)
async def submit_hazard_report(
    report_in: ReportCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """Submit a crowdsourced hazard report."""
    service = ReportService(session)
    report = await service.submit_report(current_user.id, report_in)
    return report

@router.post("/{report_id}/media")
async def upload_report_media(
    report_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """Upload photo/video evidence for a hazard report."""
    file_bytes = await file.read()
    file_path = os.path.join(UPLOAD_DIR, f"{report_id}_{file.filename}")
    
    async with aiofiles.open(file_path, "wb") as f:
        await f.write(file_bytes)

    service = ReportService(session)
    media = await service.attach_media(
        report_id=report_id,
        media_url=f"/static/{report_id}_{file.filename}",
        media_bytes=file_bytes,
        media_type="image" if "image" in file.content_type else "video"
    )
    return {"message": "Media uploaded successfully", "media_id": media.id, "is_duplicate": media.is_duplicate}

@router.get("/{report_id}", response_model=ReportRead)
async def get_report_details(
    report_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Fetch report details by ID."""
    service = ReportService(session)
    return await service.get_report(report_id)

@router.put("/{report_id}/verify", response_model=ReportRead, dependencies=[Depends(require_roles([UserRole.MODERATOR, UserRole.AUTHORITY, UserRole.ADMIN, UserRole.SUPER_ADMIN]))])
async def verify_hazard_report(
    report_id: int,
    verification: ReportVerificationUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """Moderator action to verify, reject or flag a report."""
    service = ReportService(session)
    return await service.verify_report_manual(report_id, current_user.id, verification)
