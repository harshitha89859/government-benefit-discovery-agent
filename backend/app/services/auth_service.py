import logging
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from urllib.parse import urlencode

from fastapi import HTTPException, status

from app.core.config import Settings, get_settings
from app.core.security import (
    create_access_token,
    generate_reset_token,
    hash_password,
    hash_reset_token,
    verify_password,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
)

logger = logging.getLogger(__name__)


class EmailDeliveryService:
    """
    Pluggable email delivery interface for authentication workflows.

    When EMAIL_ENABLED=true and SMTP settings are configured, sends transactional
    emails over SMTP. In development mode without SMTP credentials, logs the
    reset link safely to application logs instead of returning tokens in HTTP responses.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def send_password_reset_email(
        self,
        *,
        to_email: str,
        full_name: str,
        reset_url: str,
    ) -> None:
        if not self.settings.EMAIL_ENABLED:
            if not self.settings.is_production:
                logger.info(
                    "[DEV EMAIL] Password reset requested for %s (%s). Reset link: %s",
                    full_name,
                    to_email,
                    reset_url,
                )
            else:
                logger.warning(
                    "EMAIL_ENABLED is false in production; password reset email for %s was not dispatched.",
                    to_email,
                )
            return

        message = EmailMessage()
        message["Subject"] = f"{self.settings.APP_NAME} - Password Reset Request"
        message["From"] = self.settings.SMTP_FROM_EMAIL
        message["To"] = to_email
        message.set_content(
            f"Hello {full_name},\n\n"
            f"We received a request to reset your password for {self.settings.APP_NAME}.\n"
            f"Use the link below within {self.settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES} minutes:\n\n"
            f"{reset_url}\n\n"
            "If you did not request this change, you can safely ignore this email.\n"
        )

        with smtplib.SMTP(self.settings.SMTP_HOST, self.settings.SMTP_PORT, timeout=15) as smtp:
            if self.settings.SMTP_USE_TLS:
                smtp.starttls()
            if self.settings.SMTP_USERNAME and self.settings.SMTP_PASSWORD:
                smtp.login(self.settings.SMTP_USERNAME, self.settings.SMTP_PASSWORD)
            smtp.send_message(message)


class AuthService:
    """Business logic for registration, login, and password reset workflows."""

    def __init__(
        self,
        user_repo: UserRepository,
        email_service: EmailDeliveryService | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.user_repo = user_repo
        self.settings = settings or get_settings()
        self.email_service = email_service or EmailDeliveryService(self.settings)

    def register_user(self, payload: RegisterRequest) -> User:
        if self.user_repo.get_by_email(payload.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email address is already registered.",
            )

        if self.user_repo.get_by_mobile(payload.mobile_number):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this mobile number is already registered.",
            )

        hashed = hash_password(payload.password)
        return self.user_repo.create_user_with_profile(
            full_name=payload.full_name,
            email=payload.email,
            mobile_number=payload.mobile_number,
            hashed_password=hashed,
        )

    def authenticate_user(self, payload: LoginRequest) -> tuple[User, str, int | None]:
        user = self.user_repo.get_by_email(payload.email)
        if not user or not verify_password(payload.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email address or password.",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account is inactive. Please contact support.",
            )

        if payload.remember_me:
            expires_delta = timedelta(days=self.settings.REMEMBER_ME_EXPIRE_DAYS)
            cookie_max_age: int | None = int(expires_delta.total_seconds())
        else:
            expires_delta = timedelta(minutes=self.settings.ACCESS_TOKEN_EXPIRE_MINUTES)
            cookie_max_age = None

        access_token = create_access_token(
            subject=str(user.id),
            role=user.role,
            expires_delta=expires_delta,
        )
        return user, access_token, cookie_max_age

    def initiate_password_reset(self, email: str) -> None:
        user = self.user_repo.get_by_email(email)
        if not user or not user.is_active:
            # Always return silently to prevent user enumeration
            return

        raw_token, token_hash = generate_reset_token()
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=self.settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES
        )
        self.user_repo.create_password_reset_token(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        query = urlencode({"token": raw_token})
        base_url = self.settings.FRONTEND_URL.rstrip("/")
        reset_url = f"{base_url}/reset-password?{query}"

        self.email_service.send_password_reset_email(
            to_email=user.email,
            full_name=user.full_name,
            reset_url=reset_url,
        )

    def reset_password(self, payload: ResetPasswordRequest) -> None:
        token_hash = hash_reset_token(payload.token)
        reset_token = self.user_repo.get_reset_token_by_hash(token_hash)

        if not reset_token or reset_token.used_at is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or already used password reset token.",
            )

        expires_at = reset_token.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if expires_at <= datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password reset token has expired. Please request a new one.",
            )

        user = self.user_repo.get_by_id(reset_token.user_id)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unable to reset password for this account.",
            )

        new_hashed_password = hash_password(payload.new_password)
        self.user_repo.complete_password_reset(
            user=user,
            reset_token=reset_token,
            hashed_password=new_hashed_password,
        )
