import json
import io
from datetime import datetime, timezone

import pytest
from httpx import AsyncClient
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.ai.report_verification.verifier import ReportVerifierAI
from app.core.security import get_password_hash
from app.models.report_media import ReportMedia
from app.models.report_verification_run import ReportVerificationRun
from app.models.role import UserRole
from app.models.user import User


async def register_citizen(client: AsyncClient, email: str):
    response = await client.post("/api/v1/auth/register", json={
        "full_name": "Citizen Test",
        "email": email,
        "password": "Citizen123!",
        "confirm_password": "Citizen123!",
    })
    assert response.status_code == 201
    return response.json()


@pytest.mark.asyncio
async def test_phase2_report_validation_and_ownership(
    client: AsyncClient,
    async_session: AsyncSession,
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr("app.api.v1.reports.UPLOAD_DIR", str(tmp_path))

    first = await register_citizen(client, "first-report@coastaleye.org")
    second = await register_citizen(client, "second-report@coastaleye.org")
    first_user = (
        await async_session.execute(
            select(User).where(User.email == "first-report@coastaleye.org")
        )
    ).scalar_one()
    assert first_user.is_email_verified is False
    first_headers = {"Authorization": f"Bearer {first['access_token']}"}
    second_headers = {"Authorization": f"Bearer {second['access_token']}"}

    missing_title = await client.post("/api/v1/reports/", json={
        "description": "A valid incident description.",
        "latitude": 18.9,
        "longitude": 72.8,
        "hazard_type": "COASTAL_FLOOD",
    }, headers=first_headers)
    assert missing_title.status_code == 422

    invalid_coordinates = await client.post("/api/v1/reports/", json={
        "title": "Flood at test location",
        "description": "A valid incident description.",
        "latitude": 91,
        "longitude": 72.8,
        "hazard_type": "COASTAL_FLOOD",
    }, headers=first_headers)
    assert invalid_coordinates.status_code == 422

    pune_report = await client.post("/api/v1/reports/", json={
        "title": "Pune field report",
        "description": "A valid inland incident description.",
        "latitude": 18.566520333333333,
        "longitude": 73.875681,
        "location_name": "Pune",
        "hazard_type": "COASTAL_FLOOD",
        "incident_datetime": None,
    }, headers=first_headers)
    assert pune_report.status_code == 201

    coastal_report = await client.post("/api/v1/reports/", json={
        "title": "Coastal flood report",
        "description": "A valid coastal incident description.",
        "latitude": 18.95,
        "longitude": 72.82,
        "location_name": "Bombay",
        "hazard_type": "COASTAL_FLOOD",
        "incident_datetime": None,
    }, headers=first_headers)
    assert coastal_report.status_code == 201

    mismatched_location = await client.post("/api/v1/reports/", json={
        "title": "Mismatched location report",
        "description": "A valid incident description.",
        "latitude": 18.566520333333333,
        "longitude": 73.875681,
        "location_name": "Bombay",
        "hazard_type": "COASTAL_FLOOD",
        "incident_datetime": None,
    }, headers=first_headers)
    assert mismatched_location.status_code == 422
    assert "does not match the GPS coordinates" in str(mismatched_location.json())

    created = await client.post("/api/v1/reports/", json={
        "title": "Flood at test location",
        "description": "A valid incident description.",
        "latitude": 18.9,
        "longitude": 72.8,
        "location_name": "Test Coast",
        "incident_datetime": "2025-02-01T10:30:00+05:30",
        "hazard_type": "COASTAL_FLOOD",
    }, headers=first_headers)
    assert created.status_code == 201
    report = created.json()
    assert report["report_number"].startswith("CE-")
    assert report["title"] == "Flood at test location"
    assert report["incident_datetime"] is not None
    assert report["status"] == "NEEDS_HUMAN_REVIEW"
    assert report["verification_processing_status"] == "COMPLETED"
    assert report["verification_result"]["recommendation"] == "HUMAN_REVIEW"

    image_buffer = io.BytesIO()
    Image.new("RGB", (2, 2), (25, 120, 180)).save(image_buffer, format="JPEG")
    uploaded_media = await client.post(
        f"/api/v1/reports/{report['id']}/media",
        headers=first_headers,
        files={"file": ("evidence.jpg", image_buffer.getvalue(), "image/jpeg")},
    )
    assert uploaded_media.status_code == 200
    empty_upload = await client.post(
        f"/api/v1/reports/{report['id']}/media",
        headers=first_headers,
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    unsupported_upload = await client.post(
        f"/api/v1/reports/{report['id']}/media",
        headers=first_headers,
        files={"file": ("notes.txt", b"not evidence", "text/plain")},
    )
    assert empty_upload.status_code == 400
    assert unsupported_upload.status_code == 415

    media_record = (
        await async_session.execute(
            select(ReportMedia).where(
                ReportMedia.id == uploaded_media.json()["media_id"]
            )
        )
    ).scalar_one()
    stored_file = tmp_path / media_record.storage_key
    assert stored_file.is_file()
    assert stored_file.read_bytes() == image_buffer.getvalue()
    assert media_record.file_size == len(image_buffer.getvalue())
    verification_runs = (
        await async_session.execute(
            select(ReportVerificationRun)
            .where(ReportVerificationRun.report_id == report["id"])
            .order_by(ReportVerificationRun.attempt)
        )
    ).scalars().all()
    assert [run.status for run in verification_runs] == ["COMPLETED", "COMPLETED"]

    own_reports = await client.get(
        "/api/v1/reports/my?skip=0&limit=100",
        headers=first_headers,
    )
    assert own_reports.status_code == 200
    assert any(item["id"] == report["id"] for item in own_reports.json())

    foreign = await client.get(
        f"/api/v1/reports/{report['id']}",
        headers=second_headers,
    )
    assert foreign.status_code == 403

    own = await client.get(
        f"/api/v1/reports/{report['id']}",
        headers=first_headers,
    )
    assert own.status_code == 200
    latest_result = json.loads(verification_runs[-1].result_json)
    assert latest_result["image_analysis"][0]["status"] == "MODEL_NOT_CONFIGURED"
    assert latest_result["geographic_validation"]["coastal_geofence"] == "NOT_CONFIGURED"

    citizen_verification_history = await client.get(
        f"/api/v1/reports/{report['id']}/verification",
        headers=first_headers,
    )
    assert citizen_verification_history.status_code == 403

    cancelled = await client.post(
        f"/api/v1/reports/{report['id']}/cancel",
        headers=first_headers,
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"

    history = await client.get(
        f"/api/v1/reports/{report['id']}/history",
        headers=first_headers,
    )
    assert history.status_code == 200
    events = history.json()
    assert any(event["action"] == "SUBMIT_REPORT" for event in events)
    assert any(event["action"] == "CANCEL_REPORT" for event in events)

    unauthorized_history = await client.get(
        f"/api/v1/reports/{report['id']}/history",
        headers=second_headers,
    )
    assert unauthorized_history.status_code == 403

    unauthorized_queue = await client.get(
        "/api/v1/reports/review-queue",
        headers=first_headers,
    )
    unauthorized_verification_history = await client.get(
        f"/api/v1/reports/{report['id']}/verification",
        headers=first_headers,
    )
    unauthorized_retry = await client.post(
        f"/api/v1/reports/{report['id']}/verification/retry",
        headers=first_headers,
    )
    unauthorized_decision = await client.put(
        f"/api/v1/reports/{report['id']}/verify",
        json={"status": "VERIFIED", "moderator_notes": "not permitted"},
        headers=first_headers,
    )
    assert unauthorized_queue.status_code == 403
    assert unauthorized_verification_history.status_code == 403
    assert unauthorized_retry.status_code == 403
    assert unauthorized_decision.status_code == 403


@pytest.mark.asyncio
async def test_unverified_citizen_daily_report_limit_uses_utc_day(
    client: AsyncClient,
    monkeypatch,
):
    registration = await register_citizen(client, "daily-limit@coastaleye.org")
    headers = {"Authorization": f"Bearer {registration['access_token']}"}
    current_time = [datetime(2026, 3, 1, 23, 59, tzinfo=timezone.utc)]
    monkeypatch.setattr(
        "app.services.report_service.utc_now",
        lambda: current_time[0],
    )

    verification_calls = []
    original_verify = ReportVerifierAI.compute_verification_score

    def track_verification(self, *args, **kwargs):
        verification_calls.append(kwargs.get("is_reporter_verified"))
        return original_verify(self, *args, **kwargs)

    monkeypatch.setattr(
        ReportVerifierAI,
        "compute_verification_score",
        track_verification,
    )

    async def create_report(index: int):
        return await client.post(
            "/api/v1/reports/",
            json={
                "title": f"Daily flood report {index}",
                "description": "A valid incident description.",
                "latitude": 18.9,
                "longitude": 72.8,
                "hazard_type": "COASTAL_FLOOD",
            },
            headers=headers,
        )

    for index in range(1, 4):
        response = await create_report(index)
        assert response.status_code == 201

    limited = await create_report(4)
    assert limited.status_code == 429
    assert len(verification_calls) == 3
    assert verification_calls == [False, False, False]

    current_time[0] = datetime(2026, 3, 2, 0, 1, tzinfo=timezone.utc)
    next_utc_day = await create_report(5)
    assert next_utc_day.status_code == 201
    assert verification_calls == [False, False, False, False]


@pytest.mark.asyncio
async def test_possible_duplicates_are_persisted_for_review_not_auto_rejected(
    client: AsyncClient,
    async_session: AsyncSession,
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr("app.api.v1.reports.UPLOAD_DIR", str(tmp_path))
    first = await register_citizen(client, "duplicate-first@coastaleye.org")
    second = await register_citizen(client, "duplicate-second@coastaleye.org")
    first_headers = {"Authorization": f"Bearer {first['access_token']}"}
    second_headers = {"Authorization": f"Bearer {second['access_token']}"}
    report_body = {
        "title": "Coastal flood near the old pier",
        "description": "Flood water crossed the same coastal road near the old pier.",
        "latitude": 18.9,
        "longitude": 72.8,
        "hazard_type": "COASTAL_FLOOD",
    }

    first_report = await client.post(
        "/api/v1/reports/",
        json=report_body,
        headers=first_headers,
    )
    second_report = await client.post(
        "/api/v1/reports/",
        json=dict(report_body, title="Flooding observed near the old pier"),
        headers=second_headers,
    )
    assert first_report.status_code == 201
    assert second_report.status_code == 201
    assert second_report.json()["status"] == "NEEDS_HUMAN_REVIEW"

    image_buffer = io.BytesIO()
    Image.new("RGB", (4, 4), (50, 100, 150)).save(image_buffer, format="JPEG")
    for report, headers in (
        (first_report.json(), first_headers),
        (second_report.json(), second_headers),
    ):
        upload = await client.post(
            f"/api/v1/reports/{report['id']}/media",
            headers=headers,
            files={"file": ("same-evidence.jpg", image_buffer.getvalue(), "image/jpeg")},
        )
        assert upload.status_code == 200
        if report["id"] == second_report.json()["id"]:
            assert upload.json()["is_duplicate"] is True

    second_runs = (
        await async_session.execute(
            select(ReportVerificationRun)
            .where(ReportVerificationRun.report_id == second_report.json()["id"])
            .order_by(ReportVerificationRun.attempt)
        )
    ).scalars().all()
    latest = json.loads(second_runs[-1].result_json)
    matches = latest["duplicate_analysis"]["matches"]
    assert any(
        match["matched_report_id"] == first_report.json()["id"]
        and "exact_file_hash" in match["match_methods"]
        for match in matches
    )


@pytest.mark.asyncio
async def test_moderator_can_review_evidence_retry_and_record_decision(
    client: AsyncClient,
    async_session: AsyncSession,
):
    registration = await register_citizen(client, "moderated-report@coastaleye.org")
    citizen_headers = {"Authorization": f"Bearer {registration['access_token']}"}
    report_response = await client.post(
        "/api/v1/reports/",
        json={
            "title": "High waves near the seawall",
            "description": "High waves overtopped the seawall during the morning.",
            "latitude": 18.9,
            "longitude": 72.8,
            "hazard_type": "HIGH_WAVE",
        },
        headers=citizen_headers,
    )
    assert report_response.status_code == 201
    report_id = report_response.json()["id"]

    moderator = User(
        email="report-moderator@coastaleye.org",
        hashed_password=get_password_hash("Password123!"),
        role=UserRole.MODERATOR,
    )
    async_session.add(moderator)
    await async_session.commit()
    moderator_login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": moderator.email,
            "password": "Password123!",
        },
    )
    moderator_headers = {
        "Authorization": f"Bearer {moderator_login.json()['access_token']}"
    }

    queue = await client.get(
        "/api/v1/reports/review-queue",
        headers=moderator_headers,
    )
    assert queue.status_code == 200
    assert any(item["id"] == report_id for item in queue.json())

    verification_history = await client.get(
        f"/api/v1/reports/{report_id}/verification",
        headers=moderator_headers,
    )
    assert verification_history.status_code == 200
    assert (
        verification_history.json()[0]["result"]["aggregation"]["recommendation"]
        == "HUMAN_REVIEW"
    )

    retry = await client.post(
        f"/api/v1/reports/{report_id}/verification/retry",
        headers=moderator_headers,
    )
    assert retry.status_code == 200

    decision = await client.put(
        f"/api/v1/reports/{report_id}/verify",
        json={
            "status": "VERIFIED",
            "moderator_notes": "Evidence reviewed by an authorized moderator.",
        },
        headers=moderator_headers,
    )
    assert decision.status_code == 200
    assert decision.json()["status"] == "VERIFIED"
    report_history = await client.get(
        f"/api/v1/reports/{report_id}/history",
        headers=citizen_headers,
    )
    assert report_history.status_code == 200
    assert any(
        event["action"] == "REPORT_VERIFIED"
        for event in report_history.json()
    )


@pytest.mark.asyncio
async def test_verified_citizens_keep_existing_report_limit_behavior(
    client: AsyncClient,
    async_session: AsyncSession,
    monkeypatch,
):
    registration = await register_citizen(client, "verified-citizen@coastaleye.org")
    user = (
        await async_session.execute(
            select(User).where(User.email == "verified-citizen@coastaleye.org")
        )
    ).scalar_one()
    user.is_email_verified = True
    async_session.add(user)
    await async_session.commit()

    headers = {"Authorization": f"Bearer {registration['access_token']}"}
    verification_calls = []
    original_verify = ReportVerifierAI.compute_verification_score

    def track_verification(self, *args, **kwargs):
        verification_calls.append(kwargs.get("is_reporter_verified"))
        return original_verify(self, *args, **kwargs)

    monkeypatch.setattr(
        ReportVerifierAI,
        "compute_verification_score",
        track_verification,
    )

    for index in range(1, 5):
        response = await client.post(
            "/api/v1/reports/",
            json={
                "title": f"Verified citizen report {index}",
                "description": "A valid incident description.",
                "latitude": 18.9,
                "longitude": 72.8,
                "hazard_type": "COASTAL_FLOOD",
            },
            headers=headers,
        )
        assert response.status_code == 201

    assert verification_calls == [True, True, True, True]
