import re

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.schemas.user import (
    UserResponse,
    normalize_and_validate_mobile,
    validate_full_name,
)

PASSWORD_SPECIAL_CHAR_PATTERN = re.compile(r"[!@#$%^&*()_+\-=\[\]{}|;':\",./<>?\\`~]")


def validate_password_strength(password: str) -> str:
    """Enforce password complexity policy and bcrypt 72-byte upper bound."""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Password must not exceed 72 bytes.")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must include at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must include at least one lowercase letter.")
    if not re.search(r"\d", password):
        raise ValueError("Password must include at least one number.")
    if not PASSWORD_SPECIAL_CHAR_PATTERN.search(password):
        raise ValueError("Password must include at least one special character.")
    return password


class RegisterRequest(BaseModel):
    """Citizen account registration payload."""

    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    mobile_number: str = Field(..., min_length=10, max_length=20)
    password: str = Field(..., min_length=8, max_length=72)
    confirm_password: str = Field(..., min_length=8, max_length=72)
    accept_terms: bool

    @field_validator("full_name")
    @classmethod
    def check_full_name(cls, value: str) -> str:
        return validate_full_name(value)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("mobile_number")
    @classmethod
    def check_mobile(cls, value: str) -> str:
        return normalize_and_validate_mobile(value)

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return validate_password_strength(value)

    @model_validator(mode="after")
    def validate_match_and_terms(self) -> "RegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Password and confirm password do not match.")
        if not self.accept_terms:
            raise ValueError("You must accept the Terms and Conditions to register.")
        return self


class LoginRequest(BaseModel):
    """User login credentials payload."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=72)
    remember_me: bool = False

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class ForgotPasswordRequest(BaseModel):
    """Forgot password initiation payload."""

    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class ResetPasswordRequest(BaseModel):
    """Password reset completion payload."""

    token: str = Field(..., min_length=16, max_length=512)
    new_password: str = Field(..., min_length=8, max_length=72)
    confirm_password: str = Field(..., min_length=8, max_length=72)

    @field_validator("token")
    @classmethod
    def strip_token(cls, value: str) -> str:
        return value.strip()

    @field_validator("new_password")
    @classmethod
    def check_new_password(cls, value: str) -> str:
        return validate_password_strength(value)

    @model_validator(mode="after")
    def validate_password_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("New password and confirm password do not match.")
        return self


class MessageResponse(BaseModel):
    """Standard API status message response."""

    message: str


class AuthResponse(BaseModel):
    """Authentication response payload paired with HttpOnly JWT cookie."""

    message: str
    token_type: str = "bearer"
    user: UserResponse
