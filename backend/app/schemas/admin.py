from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.permissions import UserRole


class AdminDashboardStatsResponse(BaseModel):
    total_users: int = 0
    active_users: int = 0
    admin_users: int = 0
    total_schemes: int = 0
    active_schemes: int = 0
    schemes_needing_review: int = 0
    total_documents: int = 0
    pending_documents: int = 0
    verified_documents: int = 0
    total_applications: int = 0
    confirmed_applications: int = 0
    total_submissions: int = 0
    tracked_applications: int = 0
    additional_info_requests_open: int = 0


class AdminUserItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: str
    mobile_number: str
    role: str
    is_active: bool
    is_verified: bool
    created_at: datetime


class AdminUserListResponse(BaseModel):
    items: list[AdminUserItemResponse] = Field(default_factory=list)
    total: int = 0


class AdminUserUpdateRequest(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None


class AdminSchemeItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scheme_code: str | None = None
    scheme_name: str
    department: str
    scheme_level: str
    applicable_state: str | None = None
    category: str
    verification_status: str
    is_active: bool
    official_url: str
    application_procedure: str
    last_verified_at: datetime | None = None


class AdminSchemeListResponse(BaseModel):
    items: list[AdminSchemeItemResponse] = Field(default_factory=list)
    total: int = 0


class AdminSchemeUpdateRequest(BaseModel):
    verification_status: str | None = Field(default=None, pattern="^(verified|needs_review)$")
    is_active: bool | None = None
    official_url: str | None = Field(default=None, max_length=500)
    application_procedure: str | None = Field(default=None, max_length=4000)

    @field_validator("official_url")
    @classmethod
    def check_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            raise ValueError("Official URL must start with https:// or http://")
        return cleaned
