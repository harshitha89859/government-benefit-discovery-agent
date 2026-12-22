from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.user import User
from app.repositories.application_repository import ApplicationRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.document_requirement_repository import DocumentRequirementRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.tracking_repository import TrackingRepository
from app.schemas.tracking import (
    AdminTrackingStatusUpdateRequest,
    TrackedApplicationDetailResponse,
    TrackedApplicationListResponse,
)
from app.services.official_tracking_client import OfficialStatusClient
from app.services.tracking_service import TrackingService

router = APIRouter(prefix="/admin/tracking", tags=["Admin Application Tracking"])


def _get_tracking_service(db: Session = Depends(get_db)) -> TrackingService:
    settings = get_settings()
    return TrackingService(
        tracking_repo=TrackingRepository(db),
        app_repo=ApplicationRepository(db),
        notif_repo=NotificationRepository(db),
        doc_repo=DocumentRepository(db),
        doc_req_repo=DocumentRequirementRepository(db),
        official_client=OfficialStatusClient(settings),
        settings=settings,
    )


@router.get(
    "/applications",
    response_model=TrackedApplicationListResponse,
    status_code=status.HTTP_200_OK,
    summary="List all tracked citizen applications (Admin only)",
)
def admin_list_tracked_applications(
    status_filter: str | None = Query(default=None, alias="status", max_length=50),
    search: str | None = Query(default=None, max_length=150),
    admin_user: User = Depends(require_admin_user),
    service: TrackingService = Depends(_get_tracking_service),
) -> TrackedApplicationListResponse:
    """Retrieve all tracked applications across citizens for authorized verification."""
    return service.admin_list_tracked_applications(
        status_filter=status_filter,
        search=search,
    )


@router.post(
    "/applications/{application_id}/status",
    response_model=TrackedApplicationDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Record an administrator-verified status update (Admin only)",
)
def admin_update_tracked_status(
    application_id: UUID,
    payload: AdminTrackingStatusUpdateRequest,
    admin_user: User = Depends(require_admin_user),
    service: TrackingService = Depends(_get_tracking_service),
) -> TrackedApplicationDetailResponse:
    """Persist an administrator-verified status change, timeline entry, and citizen notification."""
    return service.admin_update_status(
        admin_user=admin_user,
        application_id=application_id,
        payload=payload,
    )
