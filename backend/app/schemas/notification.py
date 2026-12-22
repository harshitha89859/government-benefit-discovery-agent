from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ApplicationNotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    citizen_id: UUID
    application_id: UUID
    scheme_name: str | None = None
    tracking_reference: str | None = None
    title: str
    message: str
    notification_type: str
    is_read: bool
    read_at: datetime | None = None
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[ApplicationNotificationResponse] = Field(default_factory=list)
    total: int = 0
    unread_count: int = 0


class UnreadCountResponse(BaseModel):
    unread_count: int = 0
