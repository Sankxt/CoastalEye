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
    ReportUpdate,
    ReportVerificationUpdate,
    ReportHistoryEvent,
    ReportVerificationRunRead,
)
from app.repositories.audit_repository import AuditRepository
from app.models.user import User
from app.models.role import UserRole, ReportStatus
from app.models.audit_log import AuditLog
from app.utils.time import ensure_utc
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
MAX_UPLOAD_BYTES = 10 * 1024 * 1024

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
    if report.status in {
        ReportStatus.VERIFIED,
        ReportStatus.REJECTED,
        ReportStatus.RESOLVED,
        ReportStatus.CANCELLED,
    }:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Evidence cannot be added to a finalized report.",
        )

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
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Choose a non-empty evidence file.",
        )

    content_type = (file.content_type or "").lower()

    supported_types = {
        "image/jpeg",
        "image/png",
        "image/webp",
        "video/mp4",
        "video/webm",
    }
    if content_type not in supported_types:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only JPEG, PNG, WebP, MP4, and WebM files are supported.",
        )

    # --------------------------------------------------------
    # Read file
    # --------------------------------------------------------

    file_bytes = await file.read(MAX_UPLOAD_BYTES + 1)

    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="The uploaded file exceeds the 10 MB limit.",
        )
    if content_type.startswith("image/"):
        try:
            from PIL import Image
            import io
            image = Image.open(io.BytesIO(file_bytes))
            image.verify()
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Malformed or unsupported image content.")
    elif content_type.startswith("video/"):
        if not (
            file_bytes.startswith(b"\x00\x00\x00") or
            file_bytes.startswith(b"\x1aE\xdf\xa3") or
            file_bytes.startswith(b"RIFF")
        ):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Malformed or unsupported video content.")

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

    try:
        media = await service.attach_media(
            report_id=report_id,
            media_url=f"/static/{safe_filename}",
            media_bytes=file_bytes,
            media_type=media_type,
            storage_key=safe_filename,
            original_filename=os.path.basename(file.filename),
            mime_type=content_type,
            file_size=len(file_bytes),
        )
    except Exception:
        if os.path.isfile(file_path):
            os.remove(file_path)
        raise

    await service.run_multistage_verification(report)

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
    "/review-queue",
    response_model=List[ReportRead],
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
async def get_report_review_queue(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
):
    return await ReportService(session).get_reports_for_review(skip, limit)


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


@router.get(
    "/{report_id}/history",
    response_model=List[ReportHistoryEvent],
)
async def get_report_history(
    report_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    service = ReportService(session)
    report = await service.get_report(report_id)

    privileged_roles = {
        UserRole.MODERATOR,
        UserRole.AUTHORITY,
        UserRole.ADMIN,
        UserRole.SUPER_ADMIN,
    }
    if report.user_id != current_user.id and current_user.role not in privileged_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view this report history.",
        )

    logs = await AuditRepository(session).get_entity_logs(
        "HazardReport",
        str(report_id),
    )
    history: List[ReportHistoryEvent] = []
    for log in logs:
        status_value = log.new_state_json
        if status_value and len(status_value) > 80:
            status_value = None
        history.append(ReportHistoryEvent(
            id=log.id,
            action=log.action,
            status=status_value,
            previous_status=log.previous_state_json,
            created_at=log.created_at,
        ))
    return history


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

    return await service.get_report_with_media(
        report_id,
        reviewer_view=current_user.role in {
            UserRole.MODERATOR,
            UserRole.AUTHORITY,
            UserRole.ADMIN,
            UserRole.SUPER_ADMIN,
        },
    )


@router.get(
    "/{report_id}/verification",
    response_model=List[ReportVerificationRunRead],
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
async def get_report_verification_history(
    report_id: int,
    session: AsyncSession = Depends(get_session),
):
    service = ReportService(session)
    await service.get_report(report_id)
    return await service.get_verification_history(report_id)


@router.post(
    "/{report_id}/verification/retry",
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
async def retry_report_verification(
    report_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    service = ReportService(session)
    await service.retry_verification(report_id, current_user.id)
    return await service.get_report_with_media(report_id, reviewer_view=True)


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

    await service.verify_report_manual(
        report_id,
        current_user.id,
        verification,
    )
    return await service.get_report_with_media(report_id, reviewer_view=True)


@router.patch(
    "/{report_id}",
    response_model=ReportRead,
)
async def update_hazard_report(
    report_id: int,
    update: ReportUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    service = ReportService(session)
    report = await service.get_report(report_id)

    if report.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only edit your own report.")
    if report.status in {
        ReportStatus.VERIFIED,
        ReportStatus.REJECTED,
        ReportStatus.RESOLVED,
        ReportStatus.CANCELLED,
    }:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This report can no longer be edited.")

    if update.title is not None:
        report.title = update.title.strip()
    if update.description is not None:
        report.description = update.description.strip()
    if update.incident_datetime is not None:
        report.incident_datetime = ensure_utc(update.incident_datetime).replace(tzinfo=None)
    if update.location_name is not None:
        report.location_name = update.location_name.strip() or None
    if update.location_accuracy is not None:
        report.location_accuracy = update.location_accuracy

    updated = await service.report_repo.update(report)
    session.add(AuditLog(
        actor_user_id=current_user.id,
        action="UPDATE_REPORT",
        target_entity="HazardReport",
        entity_id=str(report_id),
        new_state_json=update.model_dump_json(),
    ))
    await session.commit()
    return await service.get_report_with_media(updated.id)


@router.delete(
    "/{report_id}/media/{media_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_report_media(
    report_id: int,
    media_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    service = ReportService(session)
    report = await service.get_report(report_id)
    if report.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only remove media from your own report.")
    if report.status in {ReportStatus.VERIFIED, ReportStatus.REJECTED, ReportStatus.RESOLVED, ReportStatus.CANCELLED}:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Evidence cannot be removed from this report.")

    media = await service.report_repo.get_media_by_id(media_id)
    if not media or media.report_id != report_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found.")

    storage_path = os.path.join(UPLOAD_DIR, media.storage_key or os.path.basename(media.media_url))
    if media.storage_key and os.path.isfile(storage_path):
        os.remove(storage_path)
    await service.report_repo.delete_media(media)


@router.post(
    "/{report_id}/cancel",
    response_model=ReportRead,
)
async def cancel_hazard_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    service = ReportService(session)
    report = await service.get_report(report_id)
    if report.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only cancel your own report.")
    if report.status in {ReportStatus.VERIFIED, ReportStatus.REJECTED, ReportStatus.RESOLVED, ReportStatus.CANCELLED}:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This report can no longer be cancelled.")

    report.status = ReportStatus.CANCELLED
    updated = await service.report_repo.update(report)
    session.add(AuditLog(
        actor_user_id=current_user.id,
        action="CANCEL_REPORT",
        target_entity="HazardReport",
        entity_id=str(report_id),
        new_state_json="CANCELLED",
    ))
    await session.commit()
    return await service.get_report_with_media(updated.id)
