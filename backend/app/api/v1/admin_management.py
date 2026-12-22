from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.user import User
from app.schemas.admin import (
    AdminDashboardStatsResponse,
    AdminSchemeItemResponse,
    AdminSchemeListResponse,
    AdminSchemeUpdateRequest,
    AdminUserItemResponse,
    AdminUserListResponse,
    AdminUserUpdateRequest,
)
from app.services.admin_service import AdminManagementService

router = APIRouter(prefix="/admin/management", tags=["Admin Management"])


def _get_admin_service(db: Session = Depends(get_db)) -> AdminManagementService:
    return AdminManagementService(db, get_settings())


@router.get(
    "/overview",
    response_model=AdminDashboardStatsResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve portal-wide counts across users, schemes, documents, submissions, and tracking",
)
def get_admin_overview(
    admin_user: User = Depends(require_admin_user),
    service: AdminManagementService = Depends(_get_admin_service),
) -> AdminDashboardStatsResponse:
    """Return high-level governance metrics for administrators."""
    return service.get_overview_stats()


@router.get(
    "/users",
    response_model=AdminUserListResponse,
    status_code=status.HTTP_200_OK,
    summary="List and filter registered user accounts (Admin only)",
)
def list_users_for_admin(
    search: str | None = Query(default=None, max_length=120),
    role: str | None = Query(default=None, max_length=32),
    is_active: bool | None = Query(default=None),
    admin_user: User = Depends(require_admin_user),
    service: AdminManagementService = Depends(_get_admin_service),
) -> AdminUserListResponse:
    """List citizen and admin accounts without exposing password hashes."""
    return service.list_users(search=search, role=role, is_active=is_active)


@router.patch(
    "/users/{user_id}",
    response_model=AdminUserItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a user's role or activation state (Admin only)",
)
def update_user_access(
    user_id: UUID,
    payload: AdminUserUpdateRequest,
    admin_user: User = Depends(require_admin_user),
    service: AdminManagementService = Depends(_get_admin_service),
) -> AdminUserItemResponse:
    """Promote/demote user role or activate/deactivate an account cleanly."""
    return service.update_user_access(
        acting_admin=admin_user,
        target_user_id=user_id,
        payload=payload,
    )


@router.get(
    "/schemes",
    response_model=AdminSchemeListResponse,
    status_code=status.HTTP_200_OK,
    summary="List government schemes with verification and portal metadata (Admin only)",
)
def list_schemes_for_admin(
    search: str | None = Query(default=None, max_length=150),
    verification_status: str | None = Query(default=None, max_length=40),
    admin_user: User = Depends(require_admin_user),
    service: AdminManagementService = Depends(_get_admin_service),
) -> AdminSchemeListResponse:
    """List schemes for administrative review and portal management."""
    return service.list_schemes(search=search, verification_status=verification_status)


@router.patch(
    "/schemes/{scheme_id}",
    response_model=AdminSchemeItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify scheme status, toggle activation, or update official portal URL (Admin only)",
)
def update_scheme_governance(
    scheme_id: UUID,
    payload: AdminSchemeUpdateRequest,
    admin_user: User = Depends(require_admin_user),
    service: AdminManagementService = Depends(_get_admin_service),
) -> AdminSchemeItemResponse:
    """Approve scheme verification status or update approved official portal URL."""
    return service.update_scheme(scheme_id=scheme_id, payload=payload)
