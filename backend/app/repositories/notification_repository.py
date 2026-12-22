from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.models.application_notification import ApplicationNotification
from app.models.citizen_application import CitizenApplication


class NotificationRepository:
    """SQLAlchemy repository for in-app citizen application notifications."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, notification: ApplicationNotification) -> ApplicationNotification:
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        return notification

    def list_by_citizen(
        self,
        citizen_id: UUID,
        *,
        unread_only: bool = False,
        limit: int = 100,
    ) -> list[ApplicationNotification]:
        query = (
            self.db.query(ApplicationNotification)
            .options(
                joinedload(ApplicationNotification.application).joinedload(CitizenApplication.scheme),
            )
            .filter(ApplicationNotification.citizen_id == citizen_id)
        )
        if unread_only:
            query = query.filter(ApplicationNotification.is_read.is_(False))
        return query.order_by(ApplicationNotification.created_at.desc()).limit(limit).all()

    def count_unread(self, citizen_id: UUID) -> int:
        return (
            self.db.query(ApplicationNotification)
            .filter(
                ApplicationNotification.citizen_id == citizen_id,
                ApplicationNotification.is_read.is_(False),
            )
            .count()
        )

    def get_by_id_and_citizen(
        self,
        notification_id: UUID,
        citizen_id: UUID,
    ) -> ApplicationNotification | None:
        return (
            self.db.query(ApplicationNotification)
            .options(
                joinedload(ApplicationNotification.application).joinedload(CitizenApplication.scheme),
            )
            .filter(
                ApplicationNotification.id == notification_id,
                ApplicationNotification.citizen_id == citizen_id,
            )
            .first()
        )

    def save(self, notification: ApplicationNotification) -> ApplicationNotification:
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        return notification

    def mark_all_read(self, citizen_id: UUID) -> int:
        now = datetime.now(timezone.utc)
        updated_count = (
            self.db.query(ApplicationNotification)
            .filter(
                ApplicationNotification.citizen_id == citizen_id,
                ApplicationNotification.is_read.is_(False),
            )
            .update({"is_read": True, "read_at": now}, synchronize_session=False)
        )
        self.db.commit()
        return int(updated_count)
