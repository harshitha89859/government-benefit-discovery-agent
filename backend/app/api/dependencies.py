import secrets
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.permissions import UserRole, require_role
from app.core.security import decode_access_token
from app.database.session import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository

settings = get_settings()
limiter = Limiter(key_func=get_remote_address, enabled=settings.RATE_LIMIT_ENABLED)
bearer_scheme = HTTPBearer(auto_error=False)

STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def validate_csrf_for_cookie_request(request: Request) -> None:
    """Verify double-submit CSRF token when cookie authentication is used on mutating routes."""
    if request.method not in STATE_CHANGING_METHODS:
        return

    current_settings = get_settings()
    csrf_cookie = request.cookies.get(current_settings.CSRF_COOKIE_NAME)
    csrf_header = request.headers.get("X-CSRF-Token")
    if not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF validation failed. Refresh the page and try again.",
        )


def get_current_user(
    request: Request,
    bearer_credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve and validate the authenticated user from HttpOnly cookie or Bearer header."""
    current_settings = get_settings()
    cookie_token = request.cookies.get(current_settings.COOKIE_NAME)
    bearer_token = bearer_credentials.credentials if bearer_credentials else None

    token = bearer_token or cookie_token
    auth_via_cookie = bool(cookie_token and not bearer_token)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if auth_via_cookie:
        validate_csrf_for_cookie_request(request)

    payload = decode_access_token(token)
    try:
        user_id = UUID(str(payload["sub"]))
    except (ValueError, KeyError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc

    user = UserRepository(db).get_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive. Please contact support.",
        )

    return user


def require_admin_user(current_user: User = Depends(get_current_user)) -> User:
    """Dependency enforcing admin role for administrative endpoints (Module 10)."""
    require_role(current_user.role, (UserRole.ADMIN,))
    return current_user
