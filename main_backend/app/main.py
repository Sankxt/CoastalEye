import os
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.core.database import init_db
from app.core.exceptions import DomainException
from app.api.router import api_router
from app.websocket.hazard_socket import router as websocket_router

settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup tasks
    setup_logging()
    os.makedirs("uploads/reports", exist_ok=True)
    await init_db()
    yield
    # Shutdown tasks

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="CoastalEye Disaster Decision Support & Real-Time Crowdsourced Hazard Intelligence Backend",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS if settings.BACKEND_CORS_ORIGINS else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
@app.exception_handler(DomainException)
async def domain_exception_handler(request: Request, exc: DomainException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

# Static files for media uploads
if os.path.exists("uploads"):
    app.mount("/static", StaticFiles(directory="uploads"), name="static")

# Mount Routers
app.include_router(api_router)
app.include_router(websocket_router)

@app.get("/health", tags=["System Health"])
async def health_check():
    """System health check endpoint."""
    return {"status": "ok", "app": settings.PROJECT_NAME, "version": "1.0.0"}

@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to CoastalEye API",
        "docs_url": "/docs",
        "health": "/health"
    }
