from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.services.auth_service import AuthService

from app.schemas.auth import (
    SignupRequest,
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/signup",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
async def signup(
    signup_data: SignupRequest,
    session: AsyncSession = Depends(get_session),
):
    """Register a new user account."""

    service = AuthService(session)

    _, tokens = await service.register_user(signup_data)

    return tokens


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    signup_data: SignupRequest,
    session: AsyncSession = Depends(get_session),
):
    """Public citizen-registration endpoint."""
    service = AuthService(session)
    _, tokens = await service.register_user(signup_data)
    return tokens


@router.post(
    "/login",
    response_model=TokenResponse,
)
async def login(
    login_data: LoginRequest,
    session: AsyncSession = Depends(get_session),
):
    """
    Authenticate using JSON.

    This endpoint is used by the frontend application.
    """

    service = AuthService(session)

    return await service.login_user(login_data)


@router.post(
    "/token",
    response_model=TokenResponse,
)
async def token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: AsyncSession = Depends(get_session),
):
    """
    OAuth2-compatible login endpoint.

    Swagger sends:
        username
        password

    We convert the OAuth2 form data into the application's
    normal LoginRequest before passing it to AuthService.
    """

    service = AuthService(session)

    login_data = LoginRequest(
        email=form_data.username,
        password=form_data.password,
    )

    return await service.login_user(login_data)


@router.post(
    "/refresh",
    response_model=TokenResponse,
)
async def refresh(
    refresh_data: RefreshTokenRequest,
    session: AsyncSession = Depends(get_session),
):
    """Obtain a new access token using a valid refresh token."""

    service = AuthService(session)

    return await service.refresh_tokens(refresh_data.refresh_token)
