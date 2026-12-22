from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_current_user,
    limiter,
    validate_csrf_for_cookie_request,
)
from app.core.config import get_settings
from app.core.security import generate_csrf_token
from app.database.session import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


def _get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(UserRepository(db))


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new citizen account",
)
@limiter.limit(settings.RATE_LIMIT_REGISTER)
def register(
    request: Request,
    payload: RegisterRequest,
    auth_service: AuthService = Depends(_get_auth_service),
) -> AuthResponse:
    """Create a new citizen user account and basic profile."""
    user = auth_service.register_user(payload)
    return AuthResponse(
        message="Registration successful. Please sign in to continue.",
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate user and issue HttpOnly JWT cookie",
)
@limiter.limit(settings.RATE_LIMIT_LOGIN)
def login(
    request: Request,
    response: Response,
    payload: LoginRequest,
    auth_service: AuthService = Depends(_get_auth_service),
) -> AuthResponse:
    """Verify credentials and set secure HttpOnly JWT + CSRF cookies."""
    current_settings = get_settings()
    user, access_token, cookie_max_age = auth_service.authenticate_user(payload)
    csrf_token = generate_csrf_token()

    cookie_kwargs = {
        "path": "/",
        "domain": current_settings.COOKIE_DOMAIN,
        "secure": current_settings.COOKIE_SECURE,
        "samesite": current_settings.COOKIE_SAMESITE,
    }
    if cookie_max_age is not None:
        cookie_kwargs["max_age"] = cookie_max_age

    response.set_cookie(
        key=current_settings.COOKIE_NAME,
        value=access_token,
        httponly=True,
        **cookie_kwargs,
    )
    response.set_cookie(
        key=current_settings.CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        **cookie_kwargs,
    )

    return AuthResponse(
        message="Login successful.",
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Log out current user and clear auth cookies",
)
def logout(request: Request, response: Response) -> MessageResponse:
    """Clear authentication and CSRF cookies."""
    current_settings = get_settings()
    if request.cookies.get(current_settings.COOKIE_NAME):
        validate_csrf_for_cookie_request(request)

    response.delete_cookie(
        key=current_settings.COOKIE_NAME,
        path="/",
        domain=current_settings.COOKIE_DOMAIN,
        secure=current_settings.COOKIE_SECURE,
        samesite=current_settings.COOKIE_SAMESITE,
    )
    response.delete_cookie(
        key=current_settings.CSRF_COOKIE_NAME,
        path="/",
        domain=current_settings.COOKIE_DOMAIN,
        secure=current_settings.COOKIE_SECURE,
        samesite=current_settings.COOKIE_SAMESITE,
    )
    return MessageResponse(message="Logged out successfully.")


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get authenticated user details",
)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the currently authenticated user account."""
    return UserResponse.model_validate(current_user)


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Initiate password reset workflow",
)
@limiter.limit(settings.RATE_LIMIT_FORGOT_PASSWORD)
def forgot_password(
    request: Request,
    payload: ForgotPasswordRequest,
    auth_service: AuthService = Depends(_get_auth_service),
) -> MessageResponse:
    """Generate a time-limited reset token and dispatch reset instructions."""
    auth_service.initiate_password_reset(payload.email)
    return MessageResponse(
        message="If an account with that email exists, password reset instructions have been sent."
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Reset password with a valid token",
)
@limiter.limit(settings.RATE_LIMIT_FORGOT_PASSWORD)
def reset_password(
    request: Request,
    payload: ResetPasswordRequest,
    auth_service: AuthService = Depends(_get_auth_service),
) -> MessageResponse:
    """Validate reset token, update hashed password, and invalidate token."""
    auth_service.reset_password(payload)
    return MessageResponse(message="Password has been reset successfully. You may now sign in.")
