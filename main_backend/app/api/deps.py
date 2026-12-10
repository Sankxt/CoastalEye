from typing import Generator, Optional, List

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import decode_token

from app.models.user import User
from app.models.role import UserRole

from app.repositories.user_repository import UserRepository

from app.core.exceptions import (
    AuthenticationFailedException,
    PermissionDeniedException,
)

# ============================================================
# OAuth2 Authentication
# ============================================================
#
# IMPORTANT:
# Swagger OAuth2 will use this endpoint to obtain the JWT:
#
# POST /api/v1/auth/token
#
# The normal frontend JSON login endpoint remains:
#
# POST /api/v1/auth/login
#
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


# ============================================================
# Get Current Authenticated User
# ============================================================


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_session),
) -> User:
    """
    Dependency to retrieve the authenticated user from JWT bearer token.
    """

    # Decode JWT token
    payload = decode_token(token)

    # Validate token
    if not payload or payload.get("type") != "access":
        raise AuthenticationFailedException("Could not validate credentials")

    # Get user ID from JWT subject
    user_id = payload.get("sub")

    if not user_id:
        raise AuthenticationFailedException("Token subject missing")

    try:
        user_id_int = int(user_id)
    except (TypeError, ValueError):
        raise AuthenticationFailedException("Invalid token subject")

    # Fetch user from database
    repo = UserRepository(session)

    user = await repo.get_by_id(user_id_int)

    # Validate user
    if not user or not user.is_active:
        raise AuthenticationFailedException("User not found or inactive")

    return user


# ============================================================
# Role-Based Access Control
# ============================================================


def require_roles(allowed_roles: List[UserRole]):
    """
    RBAC Role-Gating Dependency.

    Allows users with one of the specified roles.

    SUPER_ADMIN is always allowed.
    """

    def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:

        if (
            current_user.role not in allowed_roles
            and current_user.role != UserRole.SUPER_ADMIN
        ):
            raise PermissionDeniedException(
                f"Action requires one of roles: " f"{[r.value for r in allowed_roles]}"
            )

        return current_user

    return role_checker


def require_citizen():
    return require_roles([UserRole.CITIZEN])


def require_moderator():
    return require_roles([
        UserRole.MODERATOR,
        UserRole.ADMIN,
        UserRole.SUPER_ADMIN,
    ])
