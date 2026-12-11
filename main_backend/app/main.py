import os
import sys
import logging

# ============================================================
# PROJECT ROOT
# ============================================================

# Ensure project root is in sys.path
sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
        )
    ),
)


from contextlib import asynccontextmanager

from fastapi import (
    FastAPI,
    HTTPException,
    Request,
)

from fastapi.middleware.cors import (
    CORSMiddleware,
)

from fastapi.responses import (
    JSONResponse,
)

from fastapi.staticfiles import (
    StaticFiles,
)
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from apscheduler.schedulers.asyncio import AsyncIOScheduler


from app.core.config import (
    get_settings,
)

from app.core.logging import (
    setup_logging,
)

from app.core.database import (
    async_session_maker,
    close_db,
    engine,
    init_db,
)
from app.services.social_media_service import SocialMediaService

from app.core.exceptions import (
    DomainException,
)

from app.api.router import (
    api_router,
)

from app.websocket.hazard_socket import (
    router as websocket_router,
)

# ============================================================
# SETTINGS
# ============================================================

settings = get_settings()
logger = logging.getLogger(__name__)


# ============================================================
# PATHS
# ============================================================

# Project root:
#
# C:\CoastalEYE_V\SEM_V_EDI\main_backend
#
# Inside Docker this will normally be:
#
# /app
#
BASE_DIR = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..",
    )
)


# Main uploads directory
UPLOADS_DIR = os.path.join(
    BASE_DIR,
    "uploads",
)


# Hazard report media directory
REPORT_UPLOAD_DIR = os.path.join(
    UPLOADS_DIR,
    "reports",
)


# ============================================================
# LIFESPAN
# ============================================================


async def purge_expired_social_media_content() -> None:
    async with async_session_maker() as session:
        service = SocialMediaService(session)
        total_purged = 0
        while True:
            batch_purged = await service.purge_expired_content()
            total_purged += batch_purged
            if batch_purged < 500:
                break

    if total_purged:
        logger.info(
            "Purged expired social-media text and author data",
            extra={"purged_posts": total_purged},
        )


@asynccontextmanager
async def lifespan(app: FastAPI):

    # --------------------------------------------------------
    # Startup
    # --------------------------------------------------------

    setup_logging()

    # Make sure report upload directory exists
    os.makedirs(
        REPORT_UPLOAD_DIR,
        exist_ok=True,
    )

    # Initialize database
    await init_db()

    await purge_expired_social_media_content()
    retention_scheduler = AsyncIOScheduler(timezone="UTC")
    retention_scheduler.add_job(
        purge_expired_social_media_content,
        "interval",
        days=1,
        id="social-media-retention",
        coalesce=True,
        max_instances=1,
    )
    retention_scheduler.start()

    try:
        yield
    finally:
        retention_scheduler.shutdown(wait=False)
        await close_db()



# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description=(
        "CoastalEye Disaster Decision Support & "
        "Real-Time Crowdsourced Hazard Intelligence "
        "Backend"
    ),
    lifespan=lifespan,
)


# ============================================================
# STATIC MEDIA FILES
# ============================================================
#
# IMPORTANT:
#
# There must be ONLY ONE /static mount.
#
# Uploaded files are stored at:
#
# uploads/reports/<filename>
#
# They are accessible through:
#
# /static/<filename>
#
# Example:
#
# uploads/reports/
#   8_1000_F_1312729115_b2Odm7REMm7NV4ySju3W38dfzn7WPU0d.jpg
#
# Browser:
#
# http://localhost:8000/static/8_1000_F_1312729115_b2Odm7REMm7NV4ySju3W38dfzn7WPU0d.jpg
#
# ============================================================

app.mount(
    "/static",
    StaticFiles(directory=REPORT_UPLOAD_DIR),
    name="static",
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=(
        settings.BACKEND_CORS_ORIGINS if settings.BACKEND_CORS_ORIGINS else ["*"]
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# DOMAIN EXCEPTION HANDLER
# ============================================================


@app.exception_handler(DomainException)
async def domain_exception_handler(
    request: Request,
    exc: DomainException,
):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
        },
    )


# ============================================================
# API ROUTERS
# ============================================================

app.include_router(api_router)


# ============================================================
# WEBSOCKET ROUTER
# ============================================================

app.include_router(websocket_router)


# ============================================================
# HEALTH CHECK
# ============================================================


@app.get(
    "/health",
    tags=["System Health"],
)
async def health_check():
    """
    Report readiness only when the database can serve a simple query.
    """

    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable",
        ) from exc

    return {
        "status": "ok",
        "app": settings.PROJECT_NAME,
        "version": "1.0.0",
    }


# ============================================================
# ROOT
# ============================================================


@app.get(
    "/",
    tags=["Root"],
)
async def root():

    return {
        "message": "Welcome to CoastalEye API",
        "docs_url": "/docs",
        "health": "/health",
    }
