from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.user import User
from app.repositories.application_repository import ApplicationRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.document_requirement_repository import DocumentRequirementRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.tracking_repository import TrackingRepository
from app.schemas.tracking import (
    AdditionalInfoActionRequest,
    ApplicationTimelineResponse,
    ManualStatusUpdateRequest,
    OfficialSyncResponse,
    StartTrackingRequest,
    TrackedApplicationDetailResponse,
    TrackedApplicationListResponse,
    TrackingStatusSnapshotResponse,
)
from app.services.official_tracking_client import OfficialStatusClient
from app.services.tracking_service import TrackingService

router = APIRouter(prefix="/tracking", tags=["Application Status Tracking"])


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
    summary="List tracked applications for authenticated citizen with status filters and search",
)
def list_tracked_applications(
    status_filter: str | None = Query(default=None, alias="status", max_length=50),
    search: str | None = Query(default=None, max_length=150),
    current_user: User = Depends(get_current_user),
    service: TrackingService = Depends(_get_tracking_service),
) -> TrackedApplicationListResponse:
    """Retrieve all tracked applications owned by the authenticated citizen."""
    return service.list_tracked_applications(
        user=current_user,
        status_filter=status_filter,
        search=search,
    )


@router.post(
    "/applications/{application_id}/start",
    response_model=TrackedApplicationDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register an official portal reference to start tracking an application",
)
def start_tracking_application(
    application_id: UUID,
    payload: StartTrackingRequest,
    current_user: User = Depends(get_current_user),
    service: TrackingService = Depends(_get_tracking_service),
) -> TrackedApplicationDetailResponse:
    """Attach portal tracking reference & submission timestamp to a citizen's application."""
    return service.start_tracking_application(
        user=current_user,
        application_id=application_id,
        payload=payload,
    )


@router.get(
    "/applications/{application_id}",
    response_model=TrackedApplicationDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve full tracking details, additional info requests, and related documents",
)
def get_tracked_application(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    service: TrackingService = Depends(_get_tracking_service),
) -> TrackedApplicationDetailResponse:
    """Retrieve tracked application details for the authenticated owner."""
    return service.get_tracked_application(user=current_user, application_id=application_id)


@router.get(
    "/applications/{application_id}/timeline",
    response_model=ApplicationTimelineResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve chronological application status and document review timeline",
)
def get_application_timeline(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    service: TrackingService = Depends(_get_tracking_service),
) -> ApplicationTimelineResponse:
    """Retrieve chronological status changes and verification events."""
    return service.get_timeline(user=current_user, application_id=application_id)


@router.get(
    "/applications/{application_id}/status",
    response_model=TrackingStatusSnapshotResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve current application status snapshot and verification indicator",
)
def get_application_status_snapshot(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    service: TrackingService = Depends(_get_tracking_service),
) -> TrackingStatusSnapshotResponse:
    """Retrieve current status and sync metadata."""
    return service.get_status_snapshot(user=current_user, application_id=application_id)


@router.post(
    "/applications/{application_id}/manual-update",
    response_model=TrackedApplicationDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Record a manual portal status update observed by the citizen",
)
def record_manual_status_update(
    application_id: UUID,
    payload: ManualStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: TrackingService = Depends(_get_tracking_service),
) -> TrackedApplicationDetailResponse:
    """Save citizen-reported portal update distinctly labeled CITIZEN_REPORTED."""
    return service.record_manual_update(
        user=current_user,
        application_id=application_id,
        payload=payload,
    )


@router.post(
    "/applications/{application_id}/additional-info-action",
    response_model=TrackedApplicationDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Record citizen completion action for an Additional Information Required request",
)
def record_additional_info_action(
    application_id: UUID,
    payload: AdditionalInfoActionRequest,
    current_user: User = Depends(get_current_user),
    service: TrackingService = Depends(_get_tracking_service),
) -> TrackedApplicationDetailResponse:
    """Record citizen response/document submission action without altering government authority."""
    return service.record_additional_info_action(
        user=current_user,
        application_id=application_id,
        action_notes=payload.action_notes,
    )


@router.post(
    "/applications/{application_id}/sync",
    response_model=OfficialSyncResponse,
    status_code=status.HTTP_200_OK,
    summary="Synchronize status via documented Official Status API when configured",
)
def sync_official_status(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    service: TrackingService = Depends(_get_tracking_service),
) -> OfficialSyncResponse:
    """Query configured official status API or report unavailable service gracefully."""
    return service.sync_official_status(user=current_user, application_id=application_id)
