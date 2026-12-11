import os
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel

from app.core.database import migrate_phase6_social_media_retention
from app.models.event_source import EventSource
from app.models.hazard_event import HazardEvent
from app.models.hazard_report import HazardReport
from app.models.role import HazardType, SeverityLevel
from app.models.social_media import SocialMediaPost
from app.models.user import User
from app.services.social_media_service import SocialMediaService
from app.utils.time import utc_now, utc_now_naive


POSTGRES_TEST_URL = os.getenv("COASTALEYE_TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_TEST_URL,
    reason="Set COASTALEYE_TEST_DATABASE_URL to an isolated PostgreSQL test database.",
)


@pytest.mark.asyncio
async def test_phase6_migration_preserves_rows_and_purges_only_social_copies():
    from sqlalchemy.engine import make_url

    url = make_url(POSTGRES_TEST_URL)
    database_name = (url.database or "").lower()
    if "test" not in database_name and "validation" not in database_name:
        pytest.fail(
            "PostgreSQL integration tests require a dedicated test database."
        )

    engine = create_async_engine(url)
    schema = f"phase6_test_{uuid.uuid4().hex[:12]}"
    raw_social_text = "Legacy public post text for migration validation."
    citizen_report_text = "Citizen report text must remain intact."

    try:
        async with engine.begin() as connection:
            await connection.execute(
                text(f'CREATE SCHEMA "{schema}"')
            )
            await connection.execute(
                text(f'SET LOCAL search_path TO "{schema}", public')
            )
            tables = [
                User.__table__,
                HazardReport.__table__,
                HazardEvent.__table__,
                EventSource.__table__,
                SocialMediaPost.__table__,
            ]
            await connection.run_sync(
                lambda sync_connection: SQLModel.metadata.create_all(
                    sync_connection,
                    tables=tables,
                    checkfirst=False,
                )
            )

            session_factory = sessionmaker(
                bind=connection,
                class_=AsyncSession,
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )
            async with session_factory() as session:
                user = User(
                    email=f"phase6-{schema}@coastaleye.org",
                    hashed_password="integration-test-only",
                )
                session.add(user)
                await session.flush()
                report = HazardReport(
                    user_id=user.id,
                    report_number=f"CE-{schema}",
                    title="Migration validation report",
                    hazard_type=HazardType.COASTAL_FLOOD,
                    description=citizen_report_text,
                    latitude=19.076,
                    longitude=72.8777,
                )
                post = SocialMediaPost(
                    platform="Bluesky",
                    post_id=(
                        "at://did:plc:phase6test/"
                        "app.bsky.feed.post/legacy"
                    ),
                    author="legacy-observer.bsky.social",
                    content=raw_social_text,
                    detected_hazard=HazardType.COASTAL_FLOOD,
                    latitude=19.076,
                    longitude=72.8777,
                    created_at=utc_now() - timedelta(days=40),
                    retention_expires_at=(
                        utc_now_naive() + timedelta(days=30)
                    ),
                )
                session.add_all([report, post])
                await session.flush()
                event = HazardEvent(
                    hazard_type=HazardType.COASTAL_FLOOD,
                    severity=SeverityLevel.HIGH,
                    latitude=19.076,
                    longitude=72.8777,
                    confidence_score=0.5,
                    source_count=1,
                    title="Legacy social candidate",
                    description=raw_social_text,
                    status="DETECTED",
                )
                session.add(event)
                await session.flush()
                source = EventSource(
                    event_id=event.id,
                    source_type="SOCIAL_MEDIA",
                    source_id=post.id,
                    confidence_score=0.5,
                    evidence_note=f"Legacy source copy: {raw_social_text}",
                )
                session.add(source)
                await session.commit()

                post_id = post.id
                report_id = report.id
                event_id = event.id
                source_id = source.id

            current_schema = (
                await connection.execute(
                    text("SELECT current_schema()")
                )
            ).scalar_one()
            seeded_counts = (
                await connection.execute(
                    text(
                        "SELECT count(*), count(*) FILTER (WHERE content IS NULL) "
                        "FROM social_media_posts"
                    )
                )
            ).one()
            assert current_schema == schema
            assert seeded_counts == (1, 0)

            await connection.execute(
                text("DROP INDEX IF EXISTS ix_social_media_posts_retention_expires_at")
            )
            await connection.execute(
                text(
                    "ALTER TABLE social_media_posts "
                    "DROP COLUMN source_url, "
                    "DROP COLUMN relevance_score, "
                    "DROP COLUMN retention_expires_at, "
                    "DROP COLUMN content_purged_at"
                )
            )
            await connection.execute(
                text(
                    "ALTER TABLE social_media_posts "
                    "ALTER COLUMN content SET NOT NULL"
                )
            )

            await migrate_phase6_social_media_retention(connection)

            schema_details = await connection.run_sync(
                lambda sync_connection: {
                    "columns": inspect(sync_connection).get_columns(
                        "social_media_posts"
                    ),
                    "unique": inspect(sync_connection).get_unique_constraints(
                        "social_media_posts"
                    ),
                    "indexes": inspect(sync_connection).get_indexes(
                        "social_media_posts"
                    ),
                    "foreign_keys": inspect(sync_connection).get_foreign_keys(
                        "event_sources"
                    ),
                }
            )
            migrated = (
                await connection.execute(
                    text(
                        "SELECT source_url, retention_expires_at "
                        "FROM social_media_posts WHERE id = :post_id"
                    ),
                    {"post_id": post_id},
                )
            ).one()

            assert {item["name"] for item in schema_details["columns"]} >= {
                "source_url",
                "relevance_score",
                "retention_expires_at",
                "content_purged_at",
            }
            assert migrated.source_url == (
                "https://bsky.app/profile/did:plc:phase6test/post/legacy"
            )
            assert migrated.retention_expires_at < utc_now_naive()
            assert any(
                item["name"] == "uq_social_media_platform_post_id"
                for item in schema_details["unique"]
            )
            assert any(
                item["name"]
                == "ix_social_media_posts_retention_expires_at"
                for item in schema_details["indexes"]
            )
            assert any(
                item["referred_table"] == "hazard_events"
                for item in schema_details["foreign_keys"]
            )

            async with session_factory() as session:
                service = SocialMediaService(session)
                assert await service.purge_expired_content() == 1
                assert await service.purge_expired_content() == 0

                post_after = await session.get(SocialMediaPost, post_id)
                event_after = await session.get(HazardEvent, event_id)
                source_after = await session.get(EventSource, source_id)
                report_after = await session.get(HazardReport, report_id)

                assert post_after.content is None
                assert post_after.author is None
                assert post_after.source_url is not None
                assert raw_social_text not in (event_after.description or "")
                assert raw_social_text not in (
                    source_after.evidence_note or ""
                )
                assert report_after.description == citizen_report_text

            await connection.execute(
                text("SET LOCAL search_path TO public")
            )
            await connection.execute(
                text(f'DROP SCHEMA "{schema}" CASCADE')
            )
    finally:
        await engine.dispose()
