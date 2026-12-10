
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
