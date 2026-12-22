import logging
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status

from app.core.config import Settings, get_settings
from app.models.application_status_history import ApplicationStatusHistory
from app.models.application_tracking_record import ApplicationTrackingRecord
from app.models.citizen_application import CitizenApplication
from app.models.user import User
from app.repositories.application_repository import ApplicationRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.document_requirement_repository import DocumentRequirementRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.tracking_repository import TrackingRepository
from app.schemas.tracking import (
    ALLOWED_STATUS_TRANSITIONS,
    TRACKING_STATUS_DESCRIPTIONS,
    AdditionalInfoRequestData,
    AdminTrackingStatusUpdateRequest,
    ApplicationTimelineResponse,
    ManualStatusUpdateRequest,
    OfficialSyncResponse,
    RelatedDocumentItem,
    StartTrackingRequest,
    TrackedApplicationDetailResponse,
    TrackedApplicationListResponse,
    TrackedApplicationSummaryResponse,
    TrackingSourceEnum,
    TrackingStatusEnum,
    TrackingStatusSnapshotResponse,
    TrackingTimelineEntry,
    TrackingVerificationEnum,
)
from app.services.notification_service import NotificationService
from app.services.official_tracking_client import (
    OfficialStatusClient,
    OfficialTrackingUnavailableError,
)

logger = logging.getLogger(__name__)


def _determine_notification_type(new_status: str) -> str:
    if new_status == TrackingStatusEnum.ADDITIONAL_INFORMATION_REQUIRED.value:
        return "ADDITIONAL_INFO_REQUIRED"
    if new_status in {TrackingStatusEnum.APPROVED.value, TrackingStatusEnum.REJECTED.value}:
        return "OUTCOME_UPDATE"
    if new_status == TrackingStatusEnum.COMPLETED.value:
        return "COMPLETED"
    if new_status == TrackingStatusEnum.DOCUMENT_VERIFICATION.value:
        return "DOCUMENT_UPDATE"
    return "STATUS_UPDATE"


def _to_summary(record: ApplicationTrackingRecord) -> TrackedApplicationSummaryResponse:
    app_obj = record.application
    scheme = app_obj.scheme if app_obj else None
    return TrackedApplicationSummaryResponse(
        id=record.id,
        application_id=record.application_id,
        scheme_id=scheme.id if scheme else app_obj.scheme_id,
        scheme_name=scheme.scheme_name if scheme else "Government Scheme",
        department=scheme.department if scheme else None,
        tracking_reference=record.tracking_reference,
        submission_date=record.submission_date,
        current_status=record.current_status,
        status_meaning=TRACKING_STATUS_DESCRIPTIONS.get(record.current_status, ""),
        tracking_source=record.tracking_source,
        verification_status=record.verification_status,
        status_description=record.status_description,
        last_checked_at=record.last_checked_at,
        last_successful_sync_at=record.last_successful_sync_at,
        updated_at=record.updated_at,
        citizen_name=record.citizen.full_name if record.citizen else None,
    )


class TrackingService:
    """Manages application status tracking, official API sync, manual updates, timelines, and notifications."""

    def __init__(
        self,
        tracking_repo: TrackingRepository,
        app_repo: ApplicationRepository,
        notif_repo: NotificationRepository,
        doc_repo: DocumentRepository,
        doc_req_repo: DocumentRequirementRepository,
        official_client: OfficialStatusClient | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.tracking_repo = tracking_repo
        self.app_repo = app_repo
        self.notif_service = NotificationService(notif_repo, tracking_repo)
        self.doc_repo = doc_repo
        self.doc_req_repo = doc_req_repo
        self.official_client = official_client or OfficialStatusClient(self.settings)

    def _validate_transition(self, previous_status: str | None, new_status: str) -> None:
        if previous_status is None:
            return
        allowed = ALLOWED_STATUS_TRANSITIONS.get(previous_status, set())
        if new_status not in allowed:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"Invalid status transition from '{previous_status}' to '{new_status}'. "
                    f"Allowed next statuses: {', '.join(sorted(allowed)) or 'None'}."
                ),
            )

    def _require_owned_application(self, user: User, application_id: UUID) -> CitizenApplication:
        app_obj = self.app_repo.get_application_by_id_and_user(application_id, user.id)
        if not app_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found.",
            )
        return app_obj

    def _require_owned_tracking(self, user: User, application_id: UUID) -> ApplicationTrackingRecord:
        record = self.tracking_repo.get_by_application_and_user(application_id, user.id)
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tracking record not found for this application.",
            )
        return record

    def _get_related_documents(self, user_id: UUID, scheme_id: UUID) -> list[RelatedDocumentItem]:
        reqs = self.doc_req_repo.list_by_scheme(scheme_id)
        req_types = {r.document_type for r in reqs}
        user_docs = self.doc_repo.list_by_user(user_id)
        matched = (
            [d for d in user_docs if d.document_type in req_types]
            if req_types
            else list(user_docs)
        )
        return [
            RelatedDocumentItem(
                document_id=d.id,
                document_title=d.document_title,
                document_type=d.document_type,
                status=d.status,
                updated_at=d.updated_at,
            )
            for d in matched
        ]

    def _to_detail(self, record: ApplicationTrackingRecord) -> TrackedApplicationDetailResponse:
        summary = _to_summary(record)
        scheme = record.application.scheme if record.application else None
        related_docs = (
            self._get_related_documents(record.citizen_id, scheme.id)
            if scheme
            else []
        )
        add_info = (
            AdditionalInfoRequestData.model_validate(record.additional_info_request)
            if record.additional_info_request
            else None
        )
        return TrackedApplicationDetailResponse(
            **summary.model_dump(),
            official_url=scheme.official_url if scheme else None,
            additional_info_request=add_info,
            last_sync_error=record.last_sync_error,
            related_documents=related_docs,
        )

    def start_tracking_application(
        self,
        *,
        user: User,
        application_id: UUID,
        payload: StartTrackingRequest,
    ) -> TrackedApplicationDetailResponse:
        """
        Register tracking for an authenticated citizen's prepared/confirmed Module 7 application
        using an official portal submission reference recorded by the citizen or future Module 8.
        """
        app_obj = self._require_owned_application(user, application_id)
        existing = self.tracking_repo.get_by_application_and_user(application_id, user.id)
        if existing:
            return self._to_detail(existing)

        sub_date = payload.submission_date or datetime.now(timezone.utc)
        desc = (
            " ".join(payload.status_description.strip().split())
            if payload.status_description
            else f"Portal reference '{payload.tracking_reference}' recorded for tracking."
        )

        record = ApplicationTrackingRecord(
            application_id=app_obj.id,
            citizen_id=user.id,
            tracking_reference=payload.tracking_reference,
            submission_date=sub_date,
            tracking_source=TrackingSourceEnum.CITIZEN_REPORTED.value,
            verification_status=TrackingVerificationEnum.CITIZEN_REPORTED.value,
            current_status=TrackingStatusEnum.SUBMITTED.value,
            status_description=desc,
        )
        saved = self.tracking_repo.create_tracking(record)

        self.tracking_repo.add_history(
            ApplicationStatusHistory(
                application_id=app_obj.id,
                previous_status=None,
                new_status=TrackingStatusEnum.SUBMITTED.value,
                event_title="Application Submission Reference Recorded",
                status_description=desc,
                update_source=TrackingSourceEnum.CITIZEN_REPORTED.value,
                verification_status=TrackingVerificationEnum.CITIZEN_REPORTED.value,
                updated_by=user.id,
                updated_at=sub_date,
            )
        )

        scheme_name = app_obj.scheme.scheme_name if app_obj.scheme else "Government Scheme"
        self.notif_service.create_event_notification(
            citizen_id=user.id,
            application_id=app_obj.id,
            title=f"Tracking Started: {scheme_name}",
            message=f"Tracking active for reference {payload.tracking_reference} (Status: SUBMITTED).",
            notification_type="STATUS_UPDATE",
        )
        logger.info("Application tracking started: app_id=%s", app_obj.id)
        return self._to_detail(saved)

    def list_tracked_applications(
        self,
        *,
        user: User,
        status_filter: str | None = None,
        search: str | None = None,
    ) -> TrackedApplicationListResponse:
        all_rows = self.tracking_repo.list_by_user(user.id)
        counts: dict[str, int] = {"ALL": len(all_rows)}
        for row in all_rows:
            counts[row.current_status] = counts.get(row.current_status, 0) + 1

        filtered = self.tracking_repo.list_by_user(
            user.id,
            status_filter=status_filter,
            search=search,
        )
        return TrackedApplicationListResponse(
            items=[_to_summary(r) for r in filtered],
            total=len(filtered),
            counts_by_status=counts,
        )

    def get_tracked_application(
        self,
        *,
        user: User,
        application_id: UUID,
    ) -> TrackedApplicationDetailResponse:
        record = self._require_owned_tracking(user, application_id)
        return self._to_detail(record)

    def get_status_snapshot(
        self,
        *,
        user: User,
        application_id: UUID,
    ) -> TrackingStatusSnapshotResponse:
        record = self._require_owned_tracking(user, application_id)
        return TrackingStatusSnapshotResponse(
            application_id=record.application_id,
            tracking_reference=record.tracking_reference,
            current_status=record.current_status,
            status_meaning=TRACKING_STATUS_DESCRIPTIONS.get(record.current_status, ""),
            tracking_source=record.tracking_source,
            verification_status=record.verification_status,
            status_description=record.status_description,
            last_checked_at=record.last_checked_at,
            last_successful_sync_at=record.last_successful_sync_at,
            updated_at=record.updated_at,
        )

    def get_timeline(
        self,
        *,
        user: User,
        application_id: UUID,
    ) -> ApplicationTimelineResponse:
        record = self._require_owned_tracking(user, application_id)
        history_rows = self.tracking_repo.list_history_by_application(application_id)

        entries: list[TrackingTimelineEntry] = [
            TrackingTimelineEntry(
                id=str(h.id),
                event_title=h.event_title,
                description=h.status_description,
                previous_status=h.previous_status,
                new_status=h.new_status,
                update_source=h.update_source,
                verification_status=h.verification_status,
                timestamp=h.updated_at,
            )
            for h in history_rows
        ]

        # Include relevant Module 5 document verification updates if scheme requirements match
        scheme = record.application.scheme if record.application else None
        if scheme:
            reqs = self.doc_req_repo.list_by_scheme(scheme.id)
            req_types = {r.document_type for r in reqs}
            docs = self.doc_repo.list_by_user(user.id)
            for doc in docs:
                if req_types and doc.document_type not in req_types:
                    continue
                for ver in doc.verifications or []:
                    v_status = ver.verification_status.upper()
                    entries.append(
                        TrackingTimelineEntry(
                            id=f"docver-{ver.id}",
                            event_title=f"Document Review ({doc.document_title}): {v_status}",
                            description=ver.rejection_reason or ver.reviewer_notes or f"Document status updated to {ver.verification_status}.",
                            previous_status=None,
                            new_status=v_status,
                            update_source=TrackingSourceEnum.DOCUMENT_VERIFICATION.value,
                            verification_status=TrackingVerificationEnum.ADMIN_VERIFIED.value,
                            timestamp=ver.reviewed_at,
                        )
                    )

        entries.sort(key=lambda e: e.timestamp)
        return ApplicationTimelineResponse(
            application_id=application_id,
            scheme_name=scheme.scheme_name if scheme else "Government Scheme",
            tracking_reference=record.tracking_reference,
            entries=entries,
        )

    def record_manual_update(
        self,
        *,
        user: User,
        application_id: UUID,
        payload: ManualStatusUpdateRequest,
    ) -> TrackedApplicationDetailResponse:
        """
        Allow citizen to record an application update observed on the official portal.
        Always marked CITIZEN_REPORTED (never OFFICIAL_VERIFIED or ADMIN_VERIFIED).
        """
        record = self._require_owned_tracking(user, application_id)
        prev_status = record.current_status
        new_status = payload.new_status.value
        self._validate_transition(prev_status, new_status)

        event_ts = payload.update_date or datetime.now(timezone.utc)
        record.current_status = new_status
        record.status_description = payload.description
        record.tracking_source = TrackingSourceEnum.CITIZEN_REPORTED.value
        record.verification_status = TrackingVerificationEnum.CITIZEN_REPORTED.value

        if new_status == TrackingStatusEnum.ADDITIONAL_INFORMATION_REQUIRED.value:
            record.additional_info_request = {
                "instructions": payload.description,
                "requested_document": payload.requested_document,
                "requested_at": event_ts.isoformat(),
                "action_completed": False,
                "action_notes": None,
                "completed_at": None,
            }

        saved = self.tracking_repo.save_tracking(record)

        self.tracking_repo.add_history(
            ApplicationStatusHistory(
                application_id=application_id,
                previous_status=prev_status,
                new_status=new_status,
                event_title=f"Citizen-Reported Status: {new_status.replace('_', ' ').title()}",
                status_description=payload.description,
                update_source=TrackingSourceEnum.CITIZEN_REPORTED.value,
                verification_status=TrackingVerificationEnum.CITIZEN_REPORTED.value,
                updated_by=user.id,
                updated_at=event_ts,
            )
        )

        scheme_name = (
            record.application.scheme.scheme_name
            if record.application and record.application.scheme
            else "Application"
        )
        self.notif_service.create_event_notification(
            citizen_id=user.id,
            application_id=application_id,
            title=f"{scheme_name}: Status Updated (Citizen Reported)",
            message=f"Status recorded as {new_status}: {payload.description}",
            notification_type=_determine_notification_type(new_status),
        )
        return self._to_detail(saved)

    def record_additional_info_action(
        self,
        *,
        user: User,
        application_id: UUID,
        action_notes: str,
    ) -> TrackedApplicationDetailResponse:
        """Allow citizen to record action taken in response to ADDITIONAL_INFORMATION_REQUIRED."""
        record = self._require_owned_tracking(user, application_id)
        if not record.additional_info_request:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No additional information request is active on this application.",
            )

        now = datetime.now(timezone.utc)
        req_data = dict(record.additional_info_request)
        req_data["action_completed"] = True
        req_data["action_notes"] = action_notes
        req_data["completed_at"] = now.isoformat()
        record.additional_info_request = req_data
        record.status_description = f"Citizen action recorded: {action_notes}"
        saved = self.tracking_repo.save_tracking(record)

        self.tracking_repo.add_history(
            ApplicationStatusHistory(
                application_id=application_id,
                previous_status=record.current_status,
                new_status=record.current_status,
                event_title="Citizen Recorded Action for Additional Information Request",
                status_description=action_notes,
                update_source=TrackingSourceEnum.CITIZEN_REPORTED.value,
                verification_status=TrackingVerificationEnum.CITIZEN_REPORTED.value,
                updated_by=user.id,
                updated_at=now,
            )
        )
        return self._to_detail(saved)

    def sync_official_status(
        self,
        *,
        user: User,
        application_id: UUID,
    ) -> OfficialSyncResponse:
        """Attempt synchronization via documented Official Status API; fail safely when unavailable."""
        record = self._require_owned_tracking(user, application_id)
        now = datetime.now(timezone.utc)
        record.last_checked_at = now

        try:
            payload = self.official_client.fetch_status(
                tracking_reference=record.tracking_reference or "",
            )
        except OfficialTrackingUnavailableError as exc:
            record.last_sync_error = str(exc)
            self.tracking_repo.save_tracking(record)
            return OfficialSyncResponse(
                application_id=record.application_id,
                synced=False,
                message=str(exc),
                current_status=record.current_status,
                verification_status=record.verification_status,
                last_checked_at=now,
                last_successful_sync_at=record.last_successful_sync_at,
            )

        prev_status = record.current_status
        new_status = payload.status
        self._validate_transition(prev_status, new_status)

        record.last_successful_sync_at = now
        record.last_sync_error = None
        record.tracking_source = TrackingSourceEnum.OFFICIAL_API.value
        record.verification_status = TrackingVerificationEnum.OFFICIAL_VERIFIED.value
        record.current_status = new_status
        record.status_description = payload.description or TRACKING_STATUS_DESCRIPTIONS.get(new_status)
        saved = self.tracking_repo.save_tracking(record)

        if new_status != prev_status or payload.description:
            self.tracking_repo.add_history(
                ApplicationStatusHistory(
                    application_id=application_id,
                    previous_status=prev_status,
                    new_status=new_status,
                    event_title=f"Official Portal Status: {new_status.replace('_', ' ').title()}",
                    status_description=saved.status_description,
                    update_source=TrackingSourceEnum.OFFICIAL_API.value,
                    verification_status=TrackingVerificationEnum.OFFICIAL_VERIFIED.value,
                    updated_by=None,
                    updated_at=now,
                )
            )
            scheme_name = (
                saved.application.scheme.scheme_name
                if saved.application and saved.application.scheme
                else "Application"
            )
            self.notif_service.create_event_notification(
                citizen_id=user.id,
                application_id=application_id,
                title=f"{scheme_name}: Official Status Synchronized",
                message=f"Official status updated to {new_status}.",
                notification_type=_determine_notification_type(new_status),
            )

        return OfficialSyncResponse(
            application_id=record.application_id,
            synced=True,
            message="Successfully synchronized with official status service.",
            current_status=saved.current_status,
            verification_status=saved.verification_status,
            last_checked_at=now,
            last_successful_sync_at=now,
        )

    # ---- Administrator Operations (RBAC Protected) ----

    def admin_list_tracked_applications(
        self,
        *,
        status_filter: str | None = None,
        search: str | None = None,
    ) -> TrackedApplicationListResponse:
        rows = self.tracking_repo.list_all_admin(status_filter=status_filter, search=search)
        counts: dict[str, int] = {"ALL": len(rows)}
        for r in rows:
            counts[r.current_status] = counts.get(r.current_status, 0) + 1
        return TrackedApplicationListResponse(
            items=[_to_summary(r) for r in rows],
            total=len(rows),
            counts_by_status=counts,
        )

    def admin_update_status(
        self,
        *,
        admin_user: User,
        application_id: UUID,
        payload: AdminTrackingStatusUpdateRequest,
    ) -> TrackedApplicationDetailResponse:
        record = self.tracking_repo.get_by_application_admin(application_id)
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tracked application not found.",
            )

        prev_status = record.current_status
        new_status = payload.new_status.value
        self._validate_transition(prev_status, new_status)

        now = datetime.now(timezone.utc)
        record.current_status = new_status
        record.status_description = payload.description
        record.tracking_source = TrackingSourceEnum.ADMIN_VERIFIED.value
        record.verification_status = TrackingVerificationEnum.ADMIN_VERIFIED.value
        if payload.tracking_reference and payload.tracking_reference.strip():
            record.tracking_reference = " ".join(payload.tracking_reference.strip().split())

        if new_status == TrackingStatusEnum.ADDITIONAL_INFORMATION_REQUIRED.value:
            record.additional_info_request = {
                "instructions": payload.instructions or payload.description,
                "requested_document": payload.requested_document,
                "requested_at": now.isoformat(),
                "action_completed": False,
                "action_notes": None,
                "completed_at": None,
            }

        saved = self.tracking_repo.save_tracking(record)

        self.tracking_repo.add_history(
            ApplicationStatusHistory(
                application_id=application_id,
                previous_status=prev_status,
                new_status=new_status,
                event_title=f"Administrator-Verified Status: {new_status.replace('_', ' ').title()}",
                status_description=payload.description,
                update_source=TrackingSourceEnum.ADMIN_VERIFIED.value,
                verification_status=TrackingVerificationEnum.ADMIN_VERIFIED.value,
                updated_by=admin_user.id,
                updated_at=now,
            )
        )

        scheme_name = (
            saved.application.scheme.scheme_name
            if saved.application and saved.application.scheme
            else "Application"
        )
        self.notif_service.create_event_notification(
            citizen_id=saved.citizen_id,
            application_id=application_id,
            title=f"{scheme_name}: Verified Update ({new_status.replace('_', ' ').title()})",
            message=payload.description,
            notification_type=_determine_notification_type(new_status),
        )
        logger.info(
            "Admin verified status update: app_id=%s status=%s",
            application_id,
            new_status,
        )
        return self._to_detail(saved)
