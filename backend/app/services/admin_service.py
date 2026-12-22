import logging
from datetime import datetime, timezone
from urllib.parse import urlparse
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.permissions import UserRole
from app.models.application_submission import ApplicationSubmission
from app.models.application_tracking_record import ApplicationTrackingRecord
from app.models.citizen_application import CitizenApplication
from app.models.citizen_document import CitizenDocument
from app.models.scheme import Scheme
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

logger = logging.getLogger(__name__)


class AdminManagementService:
    """Provides system overview analytics, user role/activation controls, and scheme governance for administrators."""

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()

    def get_overview_stats(self) -> AdminDashboardStatsResponse:
        total_users = self.db.query(User).count()
        active_users = self.db.query(User).filter(User.is_active.is_(True)).count()
        admin_users = self.db.query(User).filter(User.role == UserRole.ADMIN.value).count()

        total_schemes = self.db.query(Scheme).count()
        active_schemes = self.db.query(Scheme).filter(Scheme.is_active.is_(True)).count()
        schemes_needing_review = (
            self.db.query(Scheme)
            .filter(Scheme.verification_status != "verified")
            .count()
        )

        total_documents = self.db.query(CitizenDocument).count()
        pending_documents = (
            self.db.query(CitizenDocument)
            .filter(CitizenDocument.status.in_(["pending_verification", "uploaded"]))
            .count()
        )
        verified_documents = (
            self.db.query(CitizenDocument)
            .filter(CitizenDocument.status == "verified")
            .count()
        )

        total_applications = self.db.query(CitizenApplication).count()
        confirmed_applications = (
            self.db.query(CitizenApplication)
            .filter(CitizenApplication.status == "CONFIRMED")
            .count()
        )
        total_submissions = self.db.query(ApplicationSubmission).count()
        tracked_applications = self.db.query(ApplicationTrackingRecord).count()
        additional_info_open = (
            self.db.query(ApplicationTrackingRecord)
            .filter(ApplicationTrackingRecord.current_status == "ADDITIONAL_INFORMATION_REQUIRED")
            .count()
        )

        return AdminDashboardStatsResponse(
            total_users=total_users,
            active_users=active_users,
            admin_users=admin_users,
            total_schemes=total_schemes,
            active_schemes=active_schemes,
            schemes_needing_review=schemes_needing_review,
            total_documents=total_documents,
            pending_documents=pending_documents,
            verified_documents=verified_documents,
            total_applications=total_applications,
            confirmed_applications=confirmed_applications,
            total_submissions=total_submissions,
            tracked_applications=tracked_applications,
            additional_info_requests_open=additional_info_open,
        )

    def list_users(
        self,
        *,
        search: str | None = None,
        role: str | None = None,
        is_active: bool | None = None,
    ) -> AdminUserListResponse:
        query = self.db.query(User)
        if role and role.strip():
            query = query.filter(User.role == role.strip().lower())
        if is_active is not None:
            query = query.filter(User.is_active.is_(is_active))
        rows = query.order_by(User.created_at.desc()).all()

        if search and search.strip():
            term = search.strip().lower()
            rows = [
                u
                for u in rows
                if term in u.full_name.lower()
                or term in u.email.lower()
                or term in u.mobile_number.lower()
            ]

        return AdminUserListResponse(
            items=[AdminUserItemResponse.model_validate(u) for u in rows],
            total=len(rows),
        )

    def update_user_access(
        self,
        *,
        acting_admin: User,
        target_user_id: UUID,
        payload: AdminUserUpdateRequest,
    ) -> AdminUserItemResponse:
        target = self.db.query(User).filter(User.id == target_user_id).first()
        if not target:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User account not found.",
            )

        if target.id == acting_admin.id:
            if payload.role is not None and payload.role != UserRole.ADMIN:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Administrators cannot revoke their own admin role.",
                )
            if payload.is_active is False:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Administrators cannot deactivate their own account.",
                )

        if payload.role is not None:
            target.role = payload.role.value
        if payload.is_active is not None:
            target.is_active = payload.is_active

        self.db.add(target)
        self.db.commit()
        self.db.refresh(target)
        logger.info("Admin user access updated: target_user_id=%s", target.id)
        return AdminUserItemResponse.model_validate(target)

    def list_schemes(
        self,
        *,
        search: str | None = None,
        verification_status: str | None = None,
    ) -> AdminSchemeListResponse:
        query = self.db.query(Scheme)
        if verification_status and verification_status.strip():
            query = query.filter(Scheme.verification_status == verification_status.strip())
        rows = query.order_by(Scheme.scheme_name.asc()).all()

        if search and search.strip():
            term = search.strip().lower()
            rows = [
                s
                for s in rows
                if term in s.scheme_name.lower()
                or term in s.department.lower()
                or (s.scheme_code and term in s.scheme_code.lower())
            ]

        return AdminSchemeListResponse(
            items=[AdminSchemeItemResponse.model_validate(s) for s in rows],
            total=len(rows),
        )

    def update_scheme(
        self,
        *,
        scheme_id: UUID,
        payload: AdminSchemeUpdateRequest,
    ) -> AdminSchemeItemResponse:
        scheme = self.db.query(Scheme).filter(Scheme.id == scheme_id).first()
        if not scheme:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Government scheme not found.",
            )

        if payload.official_url is not None:
            parsed = urlparse(payload.official_url)
            host = (parsed.hostname or "").lower()
            if not any(
                host == d or host.endswith(f".{d}")
                for d in self.settings.approved_domains_list
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Official portal URL must belong to an approved government domain.",
                )
            scheme.official_url = payload.official_url

        if payload.verification_status is not None:
            scheme.verification_status = payload.verification_status
            if payload.verification_status == "verified":
                scheme.last_verified_at = datetime.now(timezone.utc)
        if payload.is_active is not None:
            scheme.is_active = payload.is_active
        if payload.application_procedure is not None and payload.application_procedure.strip():
            scheme.application_procedure = " ".join(payload.application_procedure.strip().split())

        self.db.add(scheme)
        self.db.commit()
        self.db.refresh(scheme)
        logger.info("Admin scheme updated: scheme_id=%s", scheme.id)
        return AdminSchemeItemResponse.model_validate(scheme)
