
import logging
from typing import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
)
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel

from app.core.config import get_settings


# ============================================================
# LOGGING
# ============================================================

logger = logging.getLogger(__name__)


# ============================================================
# SETTINGS
# ============================================================

settings = get_settings()


# ============================================================
# ASYNC DATABASE ENGINE
# ============================================================

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
)


# ============================================================
# ASYNC SESSION FACTORY
# ============================================================

async_session_maker = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


# ============================================================
# DATABASE MIGRATIONS
# ============================================================

async def migrate_user_email_verification(conn) -> None:
    """
    Add the email verification column to an existing users table.

    Existing records receive False because their email verification
    status has not been established by this application.
    """

    if conn.dialect.name != "postgresql":
        logger.warning(
            "Email verification migration is configured for PostgreSQL. "
            "Skipping migration for this database dialect."
        )
        return

    await conn.execute(
        text(
            """
            ALTER TABLE users
            ADD COLUMN IF NOT EXISTS is_email_verified
            BOOLEAN NOT NULL DEFAULT FALSE
            """
        )
    )

    logger.info(
        "Email verification column checked successfully."
    )


async def migrate_phase2_report_columns(conn) -> None:
    if conn.dialect.name != "postgresql":
        return

    statements = [
        "ALTER TYPE reportstatus ADD VALUE IF NOT EXISTS 'PENDING'",
        "ALTER TYPE reportstatus ADD VALUE IF NOT EXISTS 'SUBMITTED'",
        "ALTER TYPE reportstatus ADD VALUE IF NOT EXISTS 'PROCESSING'",
        "ALTER TYPE reportstatus ADD VALUE IF NOT EXISTS 'AI_PROCESSING'",
        "ALTER TYPE reportstatus ADD VALUE IF NOT EXISTS 'PENDING_VERIFICATION'",
        "ALTER TYPE reportstatus ADD VALUE IF NOT EXISTS 'UNDER_REVIEW'",
        "ALTER TYPE reportstatus ADD VALUE IF NOT EXISTS 'VERIFIED'",
        "ALTER TYPE reportstatus ADD VALUE IF NOT EXISTS 'NEEDS_HUMAN_REVIEW'",
        "ALTER TYPE reportstatus ADD VALUE IF NOT EXISTS 'REJECTED'",
        "ALTER TYPE reportstatus ADD VALUE IF NOT EXISTS 'RESOLVED'",
        "ALTER TYPE reportstatus ADD VALUE IF NOT EXISTS 'CANCELLED'",
        "ALTER TYPE reportstatus ADD VALUE IF NOT EXISTS 'EXPIRED'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'CYCLONE'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'COASTAL_FLOOD'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'HIGH_WAVE'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'COASTAL_EROSION'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'SEA_WATER_INTRUSION'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'INFRASTRUCTURE_DAMAGE'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'COASTAL_POLLUTION'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'COASTAL_LANDSLIDE'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'HIGH_TIDE'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'ROUGH_SEA'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'OIL_SPILL'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'FLOATING_DEBRIS'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'STRONG_WINDS'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'STORM_SURGE'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'TSUNAMI'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'EROSION'",
        "ALTER TYPE hazardtype ADD VALUE IF NOT EXISTS 'OTHER'",
        "ALTER TABLE hazard_reports ADD COLUMN IF NOT EXISTS report_number VARCHAR UNIQUE",
        "ALTER TABLE hazard_reports ADD COLUMN IF NOT EXISTS title VARCHAR NOT NULL DEFAULT ''",
        "ALTER TABLE hazard_reports ADD COLUMN IF NOT EXISTS location_accuracy DOUBLE PRECISION",
        "ALTER TABLE hazard_reports ADD COLUMN IF NOT EXISTS incident_datetime TIMESTAMP WITHOUT TIME ZONE",
        "ALTER TABLE hazard_reports ALTER COLUMN incident_datetime TYPE TIMESTAMP WITHOUT TIME ZONE USING incident_datetime AT TIME ZONE 'UTC'",
        "UPDATE hazard_reports SET report_number = 'CE-' || to_char(created_at, 'YYYYMMDD') || '-' || lpad(id::text, 8, '0') WHERE report_number IS NULL OR report_number = ''",
        "ALTER TABLE report_media ADD COLUMN IF NOT EXISTS storage_key VARCHAR NOT NULL DEFAULT ''",
        "ALTER TABLE report_media ADD COLUMN IF NOT EXISTS original_filename VARCHAR NOT NULL DEFAULT ''",
        "ALTER TABLE report_media ADD COLUMN IF NOT EXISTS mime_type VARCHAR NOT NULL DEFAULT ''",
        "ALTER TABLE report_media ADD COLUMN IF NOT EXISTS file_size INTEGER NOT NULL DEFAULT 0",
        "CREATE INDEX IF NOT EXISTS ix_hazard_reports_report_number ON hazard_reports(report_number)",
        "CREATE INDEX IF NOT EXISTS ix_hazard_reports_location ON hazard_reports(latitude, longitude)",
        "CREATE INDEX IF NOT EXISTS ix_hazard_reports_created_status ON hazard_reports(created_at, status)",
    ]
    for statement in statements:
        await conn.execute(text(statement))


async def migrate_phase5_map_spatial_indexes(conn) -> None:
    if conn.dialect.name != "postgresql":
        return

    statements = [
        "CREATE INDEX IF NOT EXISTS ix_map_hazard_reports_point_gist ON hazard_reports USING GIST (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326))",
        "CREATE INDEX IF NOT EXISTS ix_map_hazard_events_point_gist ON hazard_events USING GIST (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326))",
        "CREATE INDEX IF NOT EXISTS ix_map_predictions_point_gist ON predictions USING GIST (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326))",
        "CREATE INDEX IF NOT EXISTS ix_map_weather_point_gist ON weather_data USING GIST (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326))",
        "CREATE INDEX IF NOT EXISTS ix_map_alerts_point_gist ON alerts USING GIST (ST_SetSRID(ST_MakePoint(center_longitude, center_latitude), 4326))",
    ]
    for statement in statements:
        await conn.execute(text(statement))


async def migrate_phase6_social_media_retention(conn) -> None:
    if conn.dialect.name != "postgresql":
        return

    statements = [
        "ALTER TABLE social_media_posts ALTER COLUMN content DROP NOT NULL",
        "ALTER TABLE social_media_posts ADD COLUMN IF NOT EXISTS source_url VARCHAR",
        "ALTER TABLE social_media_posts ADD COLUMN IF NOT EXISTS relevance_score DOUBLE PRECISION NOT NULL DEFAULT 0",
        "ALTER TABLE social_media_posts ADD COLUMN IF NOT EXISTS retention_expires_at TIMESTAMP WITHOUT TIME ZONE",
        "ALTER TABLE social_media_posts ADD COLUMN IF NOT EXISTS content_purged_at TIMESTAMP WITHOUT TIME ZONE",
        "UPDATE social_media_posts SET source_url = 'https://bsky.app/profile/' || split_part(substring(post_id from 6), '/', 1) || '/post/' || split_part(substring(post_id from 6), '/', 3) WHERE platform = 'Bluesky' AND post_id ~ '^at://[A-Za-z0-9:._-]+/app\\.bsky\\.feed\\.post/[A-Za-z0-9._~-]+$' AND source_url IS NULL",
        "UPDATE social_media_posts SET retention_expires_at = created_at AT TIME ZONE 'UTC' + INTERVAL '30 days' WHERE retention_expires_at IS NULL",
        "ALTER TABLE social_media_posts ALTER COLUMN retention_expires_at SET NOT NULL",
        "CREATE INDEX IF NOT EXISTS ix_social_media_posts_retention_expires_at ON social_media_posts(retention_expires_at)",
    ]
    for statement in statements:
        await conn.execute(text(statement))


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

async def init_db() -> None:
    """
    Initialize database tables and apply required schema updates.

    This function:
    1. Enables PostGIS when using PostgreSQL.
    2. Creates missing SQLModel tables.
    3. Adds the email verification column if missing.
    """

    try:
        async with engine.begin() as conn:

            # ------------------------------------------------
            # Enable PostGIS
            # ------------------------------------------------

            if conn.dialect.name == "postgresql":

                await conn.execute(
                    text(
                        "CREATE EXTENSION IF NOT EXISTS postgis"
                    )
                )

                logger.info(
                    "PostGIS extension checked successfully."
                )

            # ------------------------------------------------
            # Create missing tables
            # ------------------------------------------------

            await conn.run_sync(
                SQLModel.metadata.create_all
            )

            logger.info(
                "Database tables initialized successfully."
            )

            # ------------------------------------------------
            # Apply email verification migration
            # ------------------------------------------------

            await migrate_user_email_verification(conn)
            await migrate_phase2_report_columns(conn)
            await migrate_phase5_map_spatial_indexes(conn)
            await migrate_phase6_social_media_retention(conn)

        logger.info(
            "Database initialization completed successfully."
        )

    except Exception:
        logger.exception(
            "Database initialization failed."
        )
        raise


# ============================================================
# DATABASE SESSION DEPENDENCY
# ============================================================

async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for obtaining an asynchronous database session.
    """

    async with async_session_maker() as session:

        try:
            yield session

        except Exception:
            await session.rollback()
            raise

        finally:
            await session.close()


# ============================================================
# DATABASE SHUTDOWN
# ============================================================

async def close_db() -> None:
    """
    Close the database connection pool during application shutdown.
    """

    await engine.dispose()

    logger.info(
        "Database connections closed successfully."
    )
