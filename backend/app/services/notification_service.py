from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status

from app.models.application_notification import ApplicationNotification
from app.models.user import User
from app.repositories.notification_repository import NotificationRepository
from app.repositories.tracking_repository import TrackingRepository
from app.schemas.notification import (
    ApplicationNotificationResponse,
    NotificationListResponse,
    UnreadCountResponse,
)


def _to_notification_response(
    n: ApplicationNotification,
    tracking_ref: str | None = None,
) -> ApplicationNotificationResponse:
    scheme_name = (
        n.application.scheme.scheme_name
        if n.application and n.application.scheme
        else None
    )
    return ApplicationNotificationResponse(
        id=n.id,
        citizen_id=n.citizen_id,
        application_id=n.application_id,
        scheme_name=scheme_name,
        tracking_reference=tracking_ref,
        title=n.title,
        message=n.message,
        notification_type=n.notification_type,
        is_read=n.is_read,
        read_at=n.read_at,
        created_at=n.created_at,
    )


class NotificationService:
    """Manages event-driven in-app notifications for citizen application status changes."""

    def __init__(
        self,
        notif_repo: NotificationRepository,
        tracking_repo: TrackingRepository | None = None,
    ) -> None:
        self.notif_repo = notif_repo
        self.tracking_repo = tracking_repo

    def create_event_notification(
        self,
        *,
        citizen_id: UUID,
        application_id: UUID,
        title: str,
        message: str,
        notification_type: str,
    ) -> ApplicationNotification:
        notif = ApplicationNotification(
            citizen_id=citizen_id,
            application_id=application_id,
            title=title[:200],
            message=message,
            notification_type=notification_type,
            is_read=False,
        )
        return self.notif_repo.create(notif)

    def list_notifications(
        self,
        *,
        user: User,
        unread_only: bool = False,
    ) -> NotificationListResponse:
        rows = self.notif_repo.list_by_citizen(user.id, unread_only=unread_only)
        unread = self.notif_repo.count_unread(user.id)

        ref_map: dict[UUID, str | None] = {}
        if self.tracking_repo:
            tracked = self.tracking_repo.list_by_user(user.id)
            ref_map = {t.application_id: t.tracking_reference for t in tracked}

        return NotificationListResponse(
            items=[_to_notification_response(r, ref_map.get(r.application_id)) for r in rows],
            total=len(rows),
            unread_count=unread,
        )

    def get_unread_count(self, *, user: User) -> UnreadCountResponse:
        return UnreadCountResponse(unread_count=self.notif_repo.count_unread(user.id))

    def mark_as_read(
        self,
        *,
        user: User,
        notification_id: UUID,
    ) -> ApplicationNotificationResponse:
        notif = self.notif_repo.get_by_id_and_citizen(notification_id, user.id)
        if not notif:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found.",
            )
        if not notif.is_read:
            notif.is_read = True
            notif.read_at = datetime.now(timezone.utc)
            notif = self.notif_repo.save(notif)
        return _to_notification_response(notif)

    def mark_all_as_read(self, *, user: User) -> int:
        return self.notif_repo.mark_all_read(user.id)
