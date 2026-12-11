from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.reports import router as reports_router
from app.api.v1.hazards import router as hazards_router
from app.api.v1.weather import router as weather_router
from app.api.v1.cyclones import router as cyclones_router
from app.api.v1.predictions import router as predictions_router
from app.api.v1.alerts import router as alerts_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.social_media import router as social_router
from app.api.v1.hazard_events import router as hazard_events_router
from app.api.v1.news import router as news_router
from app.api.v1.admin import router as admin_router
from app.api.v1.map import router as map_router

api_router = APIRouter(prefix="/api/v1")


api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(reports_router)
api_router.include_router(hazards_router)
api_router.include_router(weather_router)
api_router.include_router(cyclones_router)
api_router.include_router(predictions_router)
api_router.include_router(alerts_router)
api_router.include_router(notifications_router)
api_router.include_router(social_router)
api_router.include_router(hazard_events_router)
api_router.include_router(news_router)
api_router.include_router(admin_router)
api_router.include_router(map_router)
