
import re
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from app.models.role import UserRole


def _normalize_email_input(value):
    if not isinstance(value, str):
        return value

    email = value.strip().lower()
    if "@" in email:
        domain = email.rsplit("@", 1)[1]
        if re.search(r"[0-9]", domain):
            raise ValueError("Email domain cannot contain numbers.")
    return email


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    confirm_password: Optional[str] = None
    full_name: str = Field(min_length=2, max_length=50)
    phone_number: Optional[str] = None
    role: Optional[UserRole] = None

    @model_validator(mode="after")
    def validate_password_confirmation(self):
        if self.confirm_password is not None and self.password != self.confirm_password:
            raise ValueError("Password confirmation does not match.")
        return self

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return _normalize_email_input(value)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value):
        value = value.strip()

        if len(value) < 2:
            raise ValueError("Name must contain at least 2 characters.")

        if not all(
            char.isalpha() or char.isspace() or char in ".-'"
            for char in value
        ):
            raise ValueError("Full name contains invalid characters.")

        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):
        if not re.search(r"[A-Z]", value):
            raise ValueError("Password needs an uppercase letter.")

        if not re.search(r"[a-z]", value):
            raise ValueError("Password needs a lowercase letter.")

        if not re.search(r"[0-9]", value):
            raise ValueError("Password needs a number.")

        if not re.search(r"[^A-Za-z0-9]", value):
            raise ValueError("Password needs a special character.")

        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password is too long.")

        return value

    @field_validator("confirm_password")
    @classmethod
    def validate_confirm_password(cls, value):
        return value

    @field_validator("role")
    @classmethod
    def validate_public_role(cls, value):
        if value is not None and value != UserRole.CITIZEN:
            raise ValueError("Public registration may only create CITIZEN accounts.")
        return value

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value):
        if value is None or not value.strip():
            return None

        value = value.strip()

        if not re.fullmatch(r"\+?[0-9]{10,15}", value):
            raise ValueError("Enter a valid phone number.")

        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return _normalize_email_input(value)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: int
    email: str
    role: UserRole


class RefreshTokenRequest(BaseModel):
    refresh_token: str
