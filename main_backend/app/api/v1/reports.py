from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    status,
    Query,
)
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession

import os
import aiofiles
from pathlib import Path
from uuid import uuid4

from app.core.database import get_session
from app.services.report_service import ReportService
from app.schemas.report import (
    ReportCreate,
    ReportRead,
    ReportVerificationUpdate,
)
from app.models.user import User
from app.models.role import UserRole
from app.api.deps import (
    get_current_user,
    require_roles,
)

# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/reports",
    tags=["Hazard Reports"],
)


# ============================================================
# UPLOAD DIRECTORY
# ============================================================

UPLOAD_DIR = "uploads/reports"

os.makedirs(
    UPLOAD_DIR,
    exist_ok=True,
)


# ============================================================
# CREATE HAZARD REPORT
# ============================================================


@router.post(
    "/",
    response_model=ReportRead,
    status_code=status.HTTP_201_CREATED,
)
async def submit_hazard_report(
    report_in: ReportCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Submit a crowdsourced hazard report.

    The authenticated user's ID is automatically used
    as the report owner.
    """

    service = ReportService(session)

    report = await service.submit_report(
        current_user.id,
        report_in,
    )

    # Return the newly created report together with
    # any media currently attached to it.
    return await service.get_report_with_media(report.id)


# ============================================================
# UPLOAD PHOTO / VIDEO
# ============================================================


@router.post(
    "/{report_id}/media",
)
async def upload_report_media(
    report_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Upload photo/video evidence for a hazard report.

    The multipart form field must be:
        file

    Files are stored inside:
        uploads/reports/
    """

    # --------------------------------------------------------
    # Verify that the report exists
    # --------------------------------------------------------

    service = ReportService(session)

    report = await service.get_report(report_id)

    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hazard report not found")

    # --------------------------------------------------------
    # Optional ownership protection
    #
    # A citizen should only be able to attach media
    # to their own report.
    #
    # Moderators/admins are allowed as well.
    # --------------------------------------------------------

    allowed_roles = {
        UserRole.MODERATOR,
        UserRole.AUTHORITY,
        UserRole.ADMIN,
        UserRole.SUPER_ADMIN,
    }

    is_privileged_user = current_user.role in allowed_roles

    if report.user_id != current_user.id and not is_privileged_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to upload media to this report.",
        )

    # --------------------------------------------------------
    # Validate file
    # --------------------------------------------------------

    if not file.filename:
        return {"message": "No file was selected."}

    content_type = (file.content_type or "").lower()

    if not (content_type.startswith("image/") or content_type.startswith("video/")):
        return {"message": ("Only image and video files " "are supported.")}

    # --------------------------------------------------------
    # Read file
    # --------------------------------------------------------

    file_bytes = await file.read(10 * 1024 * 1024)

    if not file_bytes:
        return {"message": "The uploaded file is empty."}
    if len(file_bytes) >= 10 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="The uploaded file exceeds the 10 MB limit.",
        )

    # --------------------------------------------------------
    # Create safe-ish filename
    #
    # Keep the original extension but avoid path traversal.
    # --------------------------------------------------------

    original_extension = Path(file.filename).suffix.lower()
    safe_filename = f"{report_id}_{uuid4().hex}{original_extension}"

    file_path = os.path.join(
        UPLOAD_DIR,
        safe_filename,
    )

    # --------------------------------------------------------
    # Save file
    # --------------------------------------------------------

    async with aiofiles.open(
        file_path,
        "wb",
    ) as f:
        await f.write(file_bytes)

    # --------------------------------------------------------
    # Determine media type
    # --------------------------------------------------------

    if content_type.startswith("image/"):
        media_type = "image"
    else:
        media_type = "video"

    # --------------------------------------------------------
    # Store media record in database
    # --------------------------------------------------------

    media = await service.attach_media(
        report_id=report_id,
        media_url=(f"/static/" f"{safe_filename}"),
        media_bytes=file_bytes,
        media_type=media_type,
    )

    return {
        "message": "Media uploaded successfully",
        "media_id": media.id,
        "is_duplicate": media.is_duplicate,
        "media_url": media.media_url,
        "media_type": media.media_type,
    }


# ============================================================
# MY REPORTS
# ============================================================


@router.get(
    "/my",
    response_model=List[ReportRead],
)
async def get_my_reports(
    skip: int = Query(
        default=0,
        ge=0,
    ),
    limit: int = Query(
        default=100,
        ge=1,
        le=100,
    ),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Return all hazard reports submitted by
    the currently authenticated citizen.

    The user ID comes from the OAuth2 token.
    """

    service = ReportService(session)

    return await service.get_user_reports(
        user_id=current_user.id,
        skip=skip,
        limit=limit,
    )


# ============================================================
# GET REPORT DETAILS
# ============================================================


@router.get(
    "/{report_id}",
    response_model=ReportRead,
)
async def get_report_details(
    report_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Fetch a hazard report by ID.

    The response also includes uploaded
    photo/video evidence.
    """

    service = ReportService(session)

    report = await service.get_report(report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hazard report not found")

    privileged_roles = {
        UserRole.MODERATOR,
        UserRole.AUTHORITY,
        UserRole.ADMIN,
        UserRole.SUPER_ADMIN,
    }
    if report.user_id != current_user.id and current_user.role not in privileged_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access this report.",
        )

    return await service.get_report_with_media(report_id)


# ============================================================
# VERIFY / REJECT / FLAG REPORT
# ============================================================


@router.put(
    "/{report_id}/verify",
    response_model=ReportRead,
    dependencies=[
        Depends(
            require_roles(
                [
                    UserRole.MODERATOR,
                    UserRole.AUTHORITY,
                    UserRole.ADMIN,
                    UserRole.SUPER_ADMIN,
                ]
            )
        )
    ],
)
async def verify_hazard_report(
    report_id: int,
    verification: ReportVerificationUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Moderator/admin action to verify,
    reject or flag a report.
    """

    service = ReportService(session)

    return await service.verify_report_manual(
        report_id,
        current_user.id,
        verification,
    )
