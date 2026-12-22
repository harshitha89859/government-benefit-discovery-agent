from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.repositories.notification_repository import NotificationRepository
from app.repositories.tracking_repository import TrackingRepository
from app.schemas.auth import MessageResponse
from app.schemas.notification import (
    ApplicationNotificationResponse,
    NotificationListResponse,
    UnreadCountResponse,
)
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])


def _get_notification_service(db: Session = Depends(get_db)) -> NotificationService:
    return NotificationService(NotificationRepository(db), TrackingRepository(db))


@router.get(
    "",
    response_model=NotificationListResponse,
    status_code=status.HTTP_200_OK,
    summary="List in-app notifications for the authenticated citizen",
)
def list_notifications(
    unread_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    service: NotificationService = Depends(_get_notification_service),
) -> NotificationListResponse:
    """Retrieve notification history generated from actual application events."""
    return service.list_notifications(user=current_user, unread_only=unread_only)


@router.get(
    "/unread-count",
    response_model=UnreadCountResponse,
    status_code=status.HTTP_200_OK,
    summary="Get unread notification badge count for the authenticated citizen",
)
def get_unread_count(
    current_user: User = Depends(get_current_user),
    service: NotificationService = Depends(_get_notification_service),
) -> UnreadCountResponse:
    """Return unread notifications count."""
    return service.get_unread_count(user=current_user)


@router.put(
    "/mark-all-read",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Mark all notifications as read for the authenticated citizen",
)
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    service: NotificationService = Depends(_get_notification_service),
) -> MessageResponse:
    """Mark every unread notification belonging to the current citizen as read."""
    count = service.mark_all_as_read(user=current_user)
    return MessageResponse(message=f"Marked {count} notification(s) as read.")


@router.put(
    "/{notification_id}/read",
    response_model=ApplicationNotificationResponse,
    status_code=status.HTTP_200_OK,
    summary="Mark a single notification as read",
)
def mark_notification_read(
    notification_id: UUID,
    current_user: User = Depends(get_current_user),
    service: NotificationService = Depends(_get_notification_service),
) -> ApplicationNotificationResponse:
    """Mark a citizen-owned notification as read."""
    return service.mark_as_read(user=current_user, notification_id=notification_id)
