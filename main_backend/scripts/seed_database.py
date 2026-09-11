import asyncio
import os
import sys

# Ensure backend root is on Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlmodel import select
from app.core.database import async_session_maker, init_db
from app.core.security import get_password_hash
from app.models.user import User
from app.models.role import UserRole, HazardType, SeverityLevel, ReportStatus, RiskLevel
from app.models.hazard_report import HazardReport
from app.models.weather import WeatherData
from app.models.cyclone import CycloneTrack
from app.models.risk_assessment import RiskZone
from app.models.news_article import NewsArticle
from app.models.social_media import SocialMediaPost

async def seed():
    print("[*] Initializing Database tables...")
    await init_db()

    async with async_session_maker() as session:
        # 1. Create Default Users (Roles)
        users = [
            User(
                email="superadmin@coastaleye.org",
                hashed_password=get_password_hash("SuperAdmin@123"),
                full_name="Super Admin",
                role=UserRole.SUPER_ADMIN,
                trust_score=100.0
            ),
            User(
                email="authority@coastaleye.org",
                hashed_password=get_password_hash("Authority@123"),
                full_name="Disaster Management Authority",
                role=UserRole.AUTHORITY,
                trust_score=95.0
            ),
            User(
                email="moderator@coastaleye.org",
                hashed_password=get_password_hash("Moderator@123"),
                full_name="Coastal Moderator",
                role=UserRole.MODERATOR,
                trust_score=90.0
            ),
            User(
                email="citizen@coastaleye.org",
                hashed_password=get_password_hash("Citizen@123"),
                full_name="Aarav Sharma",
                role=UserRole.CITIZEN,
                trust_score=75.0,
                total_reports=10,
                verified_reports=8
            ),
            User(
                email="fisherman@coastaleye.org",
                hashed_password=get_password_hash("Fisherman@123"),
                full_name="Ramesh Tandel",
                role=UserRole.FISHERMAN,
                trust_score=85.0
            )
        ]

        for u in users:
            existing = await session.execute(select(User).where(User.email == u.email))
            if not existing.scalar_one_or_none():
                session.add(u)
        
        await session.commit()
        print("[+] Users seeded.")

        # Fetch citizen ID
        citizen_res = await session.execute(select(User).where(User.email == "citizen@coastaleye.org"))
        citizen = citizen_res.scalar_one()

        # 2. Seed Sample Hazard Reports (Check if already seeded)
        existing_reports = await session.execute(select(HazardReport))
        if not existing_reports.first():
            reports = [
                HazardReport(
                    user_id=citizen.id,
                    hazard_type=HazardType.HIGH_WAVE,
                    severity=SeverityLevel.HIGH,
                    description="Massive rough swells breaking over sea wall near Gateway of India.",
                    latitude=18.9220,
                    longitude=72.8347,
                    location_name="Mumbai Harbor",
                    status=ReportStatus.VERIFIED,
                    ai_confidence_score=0.88,
                    crowd_confidence_score=75.0,
                    weather_validated=True
                ),
                HazardReport(
                    user_id=citizen.id,
                    hazard_type=HazardType.COASTAL_FLOOD,
                    severity=SeverityLevel.MEDIUM,
                    description="High tide water ingress into local coastal road.",
                    latitude=16.9902,
                    longitude=73.3120,
                    location_name="Ratnagiri Beach",
                    status=ReportStatus.VERIFIED,
                    ai_confidence_score=0.82,
                    crowd_confidence_score=50.0,
                    weather_validated=True
                )
            ]
            for r in reports:
                session.add(r)

        # 3. Seed Weather Data
        existing_weather = await session.execute(select(WeatherData))
        if not existing_weather.first():
            weather_records = [
                WeatherData(
                    latitude=18.9220,
                    longitude=72.8347,
                    location_name="Mumbai Coastal Station",
                    temperature=29.5,
                    humidity=85.0,
                    pressure=1004.0,
                    wind_speed=52.0,
                    wind_direction=240.0,
                    rainfall=45.0,
                    wave_height=3.4,
                    wave_period=9.5,
                    tide_level=3.8
                ),
                WeatherData(
                    latitude=16.9902,
                    longitude=73.3120,
                    location_name="Ratnagiri Buoy Station",
                    temperature=28.0,
                    humidity=90.0,
                    pressure=998.0,
                    wind_speed=65.0,
                    wind_direction=260.0,
                    rainfall=70.0,
                    wave_height=4.2,
                    wave_period=11.0,
                    tide_level=4.1
                )
            ]
            for w in weather_records:
                session.add(w)

        # 4. Seed Active Cyclone Track (Demo Storm: Cyclone Tej)
        existing_cyclone = await session.execute(select(CycloneTrack))
        if not existing_cyclone.first():
            cyclone_tracks = [
                CycloneTrack(
                    cyclone_id="CYCLONE-TEJ-2026",
                    name="Cyclone Tej",
                    latitude=17.5,
                    longitude=71.2,
                    max_wind_speed_knots=75.0,
                    central_pressure_hpa=982.0,
                    category="Very Severe Cyclonic Storm",
                    movement_speed_kmh=18.0,
                    movement_direction_deg=35.0
                ),
                CycloneTrack(
                    cyclone_id="CYCLONE-TEJ-2026",
                    name="Cyclone Tej",
                    latitude=18.6,
                    longitude=72.1,
                    max_wind_speed_knots=85.0,
                    central_pressure_hpa=974.0,
                    category="Extremely Severe Cyclonic Storm",
                    movement_speed_kmh=20.0,
                    movement_direction_deg=30.0,
                    is_forecast_point=True
                )
            ]
            for c in cyclone_tracks:
                session.add(c)

        # 5. Seed Risk Zones
        existing_zones = await session.execute(select(RiskZone))
        if not existing_zones.first():
            risk_zones = [
                RiskZone(
                    zone_name="North Konkan Coastal Belt",
                    center_latitude=18.9,
                    center_longitude=72.8,
                    radius_km=40.0,
                    cyclone_risk=72.0,
                    flood_risk=65.0,
                    wave_risk=80.0,
                    composite_risk_score=72.5,
                    overall_risk_level=RiskLevel.HIGH,
                    active_hazard_count=4
                ),
                RiskZone(
                    zone_name="South Konkan & Ratnagiri Coast",
                    center_latitude=16.9,
                    center_longitude=73.3,
                    radius_km=50.0,
                    cyclone_risk=85.0,
                    flood_risk=78.0,
                    wave_risk=90.0,
                    composite_risk_score=84.2,
                    overall_risk_level=RiskLevel.EXTREME,
                    active_hazard_count=6
                )
            ]
            for rz in risk_zones:
                session.add(rz)

        # 6. Seed Sample News & Social Media Posts
        existing_news = await session.execute(select(NewsArticle))
        if not existing_news.first():
            news = [
                NewsArticle(
                    title="IMD Issues Red Alert for Mumbai and Ratnagiri as Cyclone Intensifies",
                    source_publisher="Disaster Management Bulletin",
                    article_url="https://bulletin.imd.gov.in/news/cyclone-alert-konkan-2026",
                    content_snippet="Fishermen advised strictly not to venture into deep sea as high waves up to 4.5m expected across Ratnagiri and Mumbai coast.",
                    detected_hazard=HazardType.CYCLONE,
                    extracted_location="Mumbai",
                    latitude=18.9220,
                    longitude=72.8347,
                    urgency_score=0.90,
                    severity=SeverityLevel.EXTREME,
                    is_breaking=True
                )
            ]
            for n in news:
                session.add(n)

        existing_posts = await session.execute(select(SocialMediaPost))
        if not existing_posts.first():
            posts = [
                SocialMediaPost(
                    platform="Twitter/X",
                    post_id="post_1001",
                    author="@coastal_guard",
                    content="Huge waves crashing over the seawall in Ratnagiri. Please evacuate low lying spots immediately #cyclonealert #flood",
                    detected_hazard=HazardType.HIGH_WAVE,
                    extracted_location="Ratnagiri",
                    latitude=16.9902,
                    longitude=73.3120,
                    sentiment_score=-0.8,
                    urgency_score=0.85,
                    severity=SeverityLevel.HIGH
                )
            ]
            for p in posts:
                session.add(p)

        await session.commit()
        print("[+] Database seeding check complete (all demo data present).")

if __name__ == "__main__":
    asyncio.run(seed())
