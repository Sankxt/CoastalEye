
from typing import Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.user_repository import UserRepository
from app.models.user import User
from app.models.role import UserRole

from app.schemas.auth import (
    SignupRequest,
    LoginRequest,
    TokenResponse
)

from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token
)

from app.core.exceptions import (
    AuthenticationFailedException,
    DuplicateResourceException,
    ValidationException
)


class AuthService:

    def __init__(self, session: AsyncSession):
        self.user_repo = UserRepository(session)

    async def register_user(
        self,
        signup_data: SignupRequest
    ) -> Tuple[User, TokenResponse]:

        # Check whether the email is already registered
        existing = await self.user_repo.get_by_email(signup_data.email)

        if existing:
            raise DuplicateResourceException(
                "A user with this email address already exists."
            )

        # Public registrations always receive CITIZEN role
        user = User(
            email=signup_data.email,
            hashed_password=get_password_hash(signup_data.password),
            full_name=signup_data.full_name,
            role=UserRole.CITIZEN,
            phone_number=signup_data.phone_number
        )

        # Save user in database
        created_user = await self.user_repo.create(user)

        # Generate JWT tokens
        access_token = create_access_token(
            subject=created_user.id,
            role=created_user.role.value
        )

        refresh_token = create_refresh_token(
            subject=created_user.id
        )

        tokens = TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            user_id=created_user.id,
            email=created_user.email,
            role=created_user.role
        )

        return created_user, tokens

    async def login_user(
        self,
        login_data: LoginRequest
    ) -> TokenResponse:

        user = await self.user_repo.get_by_email(login_data.email)

        if not user or not verify_password(
            login_data.password,
            user.hashed_password
        ):
            raise AuthenticationFailedException(
                "Invalid email or password."
            )

        if not user.is_active:
            raise AuthenticationFailedException(
                "User account is inactive. Please contact support."
            )

        access_token = create_access_token(
            subject=user.id,
            role=user.role.value
        )

        refresh_token = create_refresh_token(
            subject=user.id
        )

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            user_id=user.id,
            email=user.email,
            role=user.role
        )

    async def refresh_tokens(
        self,
        refresh_token: str
    ) -> TokenResponse:

        payload = decode_token(refresh_token)

        if not payload or payload.get("type") != "refresh":
            raise AuthenticationFailedException(
                "Invalid or expired refresh token."
            )

        try:
            user_id = int(payload.get("sub"))
        except (TypeError, ValueError):
            raise AuthenticationFailedException(
                "Invalid refresh token."
            )

        user = await self.user_repo.get_by_id(user_id)

        if not user or not user.is_active:
            raise AuthenticationFailedException(
                "User not found or inactive."
            )

        new_access = create_access_token(
            subject=user.id,
            role=user.role.value
        )

        new_refresh = create_refresh_token(
            subject=user.id
        )

        return TokenResponse(
            access_token=new_access,
            refresh_token=new_refresh,
            token_type="bearer",
            user_id=user.id,
            email=user.email,
            role=user.role
        )
