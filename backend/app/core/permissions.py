from enum import Enum
from fastapi import HTTPException, status


class UserRole(str, Enum):
    """Supported platform user roles for RBAC across all modules."""

    USER = "user"
    ADMIN = "admin"


def require_role(user_role: str, allowed_roles: tuple[UserRole, ...]) -> None:
    """Verify the authenticated user holds one of the permitted roles."""
    allowed_values = {role.value for role in allowed_roles}
    if user_role not in allowed_values:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action.",
        )
