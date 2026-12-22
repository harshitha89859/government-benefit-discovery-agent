import logging
from datetime import datetime, timezone
from urllib.parse import urlparse
from uuid import UUID

from fastapi import HTTPException, UploadFile, status

from app.core.config import Settings, get_settings
from app.models.application_status_history import ApplicationStatusHistory
from app.models.application_submission import ApplicationSubmission
from app.models.application_tracking_record import ApplicationTrackingRecord
from app.models.citizen_application import CitizenApplication
from app.models.scheme import Scheme
from app.models.user import User
from app.repositories.application_repository import ApplicationRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.document_requirement_repository import DocumentRequirementRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.scheme_repository import SchemeRepository
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.tracking_repository import TrackingRepository
from app.schemas.application import ApplicationStatusEnum
from app.schemas.citizen_document import DocumentTypeEnum
from app.schemas.submission import (
    ApplicationReadinessResponse,
    OfficialPortalInfoResponse,
    ReadinessDocumentItem,
    ReadinessStatusEnum,
    ReadyApplicationItemResponse,
    SubmissionConfirmationSourceEnum,
    SubmissionRecordResponse,
    validate_submission_fields,
)
from app.schemas.tracking import (
    TrackingSourceEnum,
    TrackingStatusEnum,
    TrackingVerificationEnum,
)
from app.services.application_mapping_service import validate_application_fields
from app.services.document_requirement_service import DocumentRequirementService
from app.services.document_service import DocumentService
from app.services.file_storage_service import FileStorageBackend, get_file_storage_service
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

READINESS_LABELS: dict[str, str] = {
    ReadinessStatusEnum.READY_FOR_SUBMISSION.value: "Ready for Submission",
    ReadinessStatusEnum.INCOMPLETE_APPLICATION.value: "Incomplete Application",
    ReadinessStatusEnum.MISSING_REQUIRED_DOCUMENTS.value: "Missing Required Documents",
    ReadinessStatusEnum.PENDING_DOCUMENT_VERIFICATION.value: "Pending Document Verification",
    ReadinessStatusEnum.NEEDS_REVIEW.value: "Needs Review",
}


def extract_verified_portal_details(
    scheme: Scheme | None,
    approved_domains: list[str],
) -> tuple[bool, str, str | None, str | None]:
    """
    Validate official government portal URL from scheme catalog without inventing URLs.
    Returns (is_available, portal_name, portal_url, unavailable_message).
    """
    if not scheme or not scheme.official_url or not scheme.official_url.strip():
        return (
            False,
            "Unavailable",
            None,
            "Official application portal information is currently unavailable.",
        )

    url = scheme.official_url.strip()
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"http", "https"} or not host:
        return (
            False,
            "Unavailable",
            None,
            "Official application portal information is currently unavailable.",
        )

    domain_ok = any(host == d or host.endswith(f".{d}") for d in approved_domains)
    if not domain_ok:
        return (
            False,
            f"Unverified Portal ({host})",
            None,
            "Official application portal information is currently unavailable.",
        )

    portal_name = f"{scheme.scheme_name} Portal ({host})"
    return True, portal_name, url, None


def _to_submission_response(sub: ApplicationSubmission) -> SubmissionRecordResponse:
    scheme = sub.scheme
    ack = sub.acknowledgement_file
    label = (
        "Official Portal Confirmation"
        if sub.confirmation_source == SubmissionConfirmationSourceEnum.OFFICIAL_API.value
        else "Citizen-Reported Submission"
    )
    return SubmissionRecordResponse(
        id=sub.id,
        application_id=sub.application_id,
        citizen_id=sub.citizen_id,
        scheme_id=sub.scheme_id,
        scheme_name=scheme.scheme_name if scheme else "Government Scheme",
        department=scheme.department if scheme else "",
        portal_name=sub.portal_name,
        portal_url=sub.portal_url,
        reference_number=sub.reference_number,
        submission_date=sub.submission_date,
        acknowledgement_file_id=sub.acknowledgement_file_id,
        acknowledgement_filename=ack.original_filename if ack else None,
        submission_notes=sub.submission_notes,
        submission_recorded_at=sub.submission_recorded_at,
        confirmation_source=sub.confirmation_source,
        confirmation_label=label,
        created_at=sub.created_at,
        updated_at=sub.updated_at,
    )


class SubmissionService:
    """Orchestrates Module 8 readiness validation, official portal info, submission recording, and Module 9 handoff."""

    def __init__(
        self,
        sub_repo: SubmissionRepository,
        app_repo: ApplicationRepository,
        scheme_repo: SchemeRepository,
        doc_repo: DocumentRepository,
        doc_req_repo: DocumentRequirementRepository,
        tracking_repo: TrackingRepository,
        notif_repo: NotificationRepository,
        storage: FileStorageBackend | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.sub_repo = sub_repo
        self.app_repo = app_repo
        self.scheme_repo = scheme_repo
        self.doc_repo = doc_repo
        self.doc_req_repo = doc_req_repo
        self.tracking_repo = tracking_repo
        self.notif_service = NotificationService(notif_repo, tracking_repo)
        self.storage = storage or get_file_storage_service()

    def _require_owned_application(self, user: User, application_id: UUID) -> CitizenApplication:
        app_obj = self.app_repo.get_application_by_id_and_user(application_id, user.id)
        if not app_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found.",
            )
        return app_obj

    def _evaluate_readiness_obj(
        self,
        *,
        user: User,
        app_obj: CitizenApplication,
    ) -> ApplicationReadinessResponse:
        scheme = app_obj.scheme
        _, val_summary, _ = validate_application_fields(
            app_obj.form.fields if app_obj.form else [],
            app_obj.field_values or {},
        )

        is_confirmed = app_obj.status == ApplicationStatusEnum.CONFIRMED.value
        all_fields_complete = bool(val_summary["is_valid"])

        checklist = DocumentRequirementService(
            self.scheme_repo,
            self.doc_req_repo,
            self.doc_repo,
        ).get_scheme_checklist(user=user, scheme_id=app_obj.scheme_id)
        comp = checklist.completion

        doc_items = [
            ReadinessDocumentItem(
                document_name=item.requirement.document_name,
                document_type=item.requirement.document_type,
                is_mandatory=item.requirement.is_mandatory,
                status=item.status,
                is_satisfied=item.is_satisfied,
                is_missing=item.is_missing,
                matched_document_title=item.matched_document_title,
            )
            for item in [*checklist.mandatory_documents, *checklist.optional_documents]
        ]

        portal_ok, _, _, portal_err = extract_verified_portal_details(
            scheme,
            self.settings.approved_domains_list,
        )

        blockers: list[str] = []
        warnings: list[str] = []

        if not is_confirmed or not all_fields_complete:
            readiness_status = ReadinessStatusEnum.INCOMPLETE_APPLICATION.value
            if not is_confirmed:
                blockers.append(
                    "Application must be reviewed and confirmed in Application Prep before submission."
                )
            if not all_fields_complete:
                missing_names = [m["field_label"] for m in val_summary["missing_required_fields"]]
                if missing_names:
                    blockers.append("Missing required fields: " + ", ".join(missing_names))
                if val_summary["field_errors"]:
                    blockers.append(
                        "Validation errors exist in: "
                        + ", ".join(val_summary["field_errors"].keys())
                    )
        elif comp.mandatory_missing > 0:
            readiness_status = ReadinessStatusEnum.MISSING_REQUIRED_DOCUMENTS.value
            blockers.append(
                f"{comp.mandatory_missing} mandatory document(s) are missing, rejected, or expired."
            )
        elif comp.mandatory_verified < comp.mandatory_total:
            readiness_status = ReadinessStatusEnum.PENDING_DOCUMENT_VERIFICATION.value
            warnings.append(
                f"{comp.mandatory_total - comp.mandatory_verified} mandatory document(s) are uploaded "
                "and awaiting administrator verification in My Documents."
            )
        elif not portal_ok or (scheme and scheme.verification_status != "verified"):
            readiness_status = ReadinessStatusEnum.NEEDS_REVIEW.value
            if scheme and scheme.verification_status != "verified":
                warnings.append(
                    "Scheme guidelines require citizen verification directly on the official portal."
                )
        else:
            readiness_status = ReadinessStatusEnum.READY_FOR_SUBMISSION.value

        can_proceed = is_confirmed and all_fields_complete and comp.mandatory_missing == 0 and portal_ok

        return ApplicationReadinessResponse(
            application_id=app_obj.id,
            scheme_id=app_obj.scheme_id,
            scheme_name=scheme.scheme_name if scheme else "Government Scheme",
            department=scheme.department if scheme else "",
            application_status=app_obj.status,
            readiness_status=readiness_status,
            readiness_label=READINESS_LABELS[readiness_status],
            can_proceed_to_portal=can_proceed,
            is_application_confirmed=is_confirmed,
            all_mandatory_fields_complete=all_fields_complete,
            missing_required_fields=val_summary["missing_required_fields"],
            field_errors=val_summary["field_errors"],
            mandatory_docs_total=comp.mandatory_total,
            mandatory_docs_uploaded=comp.mandatory_uploaded,
            mandatory_docs_verified=comp.mandatory_verified,
            mandatory_docs_missing=comp.mandatory_missing,
            document_items=doc_items,
            blockers=blockers,
            warnings=warnings,
        )

    def list_ready_applications(self, *, user: User) -> list[ReadyApplicationItemResponse]:
        apps = self.app_repo.list_applications_by_user(user.id)
        existing_subs = {
            sub.application_id: sub
            for sub in self.sub_repo.list_by_citizen(user.id)
        }
        results: list[ReadyApplicationItemResponse] = []

        for app_obj in apps:
            full_app = self.app_repo.get_application_by_id_and_user(app_obj.id, user.id) or app_obj
            readiness = self._evaluate_readiness_obj(user=user, app_obj=full_app)
            sub = existing_subs.get(app_obj.id)
            results.append(
                ReadyApplicationItemResponse(
                    application_id=app_obj.id,
                    scheme_id=app_obj.scheme_id,
                    scheme_name=full_app.scheme.scheme_name if full_app.scheme else "Scheme",
                    department=full_app.scheme.department if full_app.scheme else "",
                    form_name=full_app.form.form_name if full_app.form else "Application Form",
                    application_status=app_obj.status,
                    completion_percentage=app_obj.completion_percentage,
                    citizen_acknowledged=app_obj.citizen_acknowledged,
                    readiness_status=readiness.readiness_status,
                    has_submission_record=sub is not None,
                    submitted_reference_number=sub.reference_number if sub else None,
                    updated_at=app_obj.updated_at,
                )
            )
        return results

    def get_readiness(
        self,
        *,
        user: User,
        application_id: UUID,
    ) -> ApplicationReadinessResponse:
        app_obj = self._require_owned_application(user, application_id)
        return self._evaluate_readiness_obj(user=user, app_obj=app_obj)

    def get_portal_info(
        self,
        *,
        user: User,
        application_id: UUID,
    ) -> OfficialPortalInfoResponse:
        app_obj = self._require_owned_application(user, application_id)
        scheme = app_obj.scheme
        available, portal_name, portal_url, unavailable_msg = extract_verified_portal_details(
            scheme,
            self.settings.approved_domains_list,
        )
        reqs = self.doc_req_repo.list_by_scheme(app_obj.scheme_id)
        req_names = [
            f"{r.document_name} ({'Mandatory' if r.is_mandatory else 'Optional'})"
            for r in reqs
        ]

        return OfficialPortalInfoResponse(
            application_id=app_obj.id,
            scheme_id=app_obj.scheme_id,
            scheme_name=scheme.scheme_name if scheme else "Government Scheme",
            department=scheme.department if scheme else "",
            portal_available=available,
            portal_name=portal_name,
            portal_url=portal_url,
            application_instructions=(
                scheme.application_procedure
                if scheme and scheme.application_procedure
                else "Follow instructions on the official government portal."
            ),
            scheme_verification_status=scheme.verification_status if scheme else "needs_review",
            required_documents=req_names,
            unavailable_message=unavailable_msg,
        )

    async def _store_acknowledgement_if_provided(
        self,
        *,
        user: User,
        reference_number: str,
        acknowledgement_file: UploadFile | None,
    ) -> UUID | None:
        if acknowledgement_file is None or not acknowledgement_file.filename:
            return None
        doc_service = DocumentService(self.doc_repo, self.storage)
        uploaded_doc = await doc_service.upload_document(
            user=user,
            file=acknowledgement_file,
            document_type=DocumentTypeEnum.OTHER,
            document_title=f"Submission Acknowledgement - {reference_number}",
            description=f"Official portal acknowledgement receipt for reference {reference_number}.",
        )
        return uploaded_doc.id

    def _sync_to_module9_tracking(
        self,
        *,
        user: User,
        sub: ApplicationSubmission,
    ) -> None:
        """Create or synchronize the linked Module 9 ApplicationTrackingRecord."""
        existing = self.tracking_repo.get_by_application_and_user(sub.application_id, user.id)
        desc = (
            sub.submission_notes
            or f"Citizen-reported submission on {sub.portal_name} (Ref: {sub.reference_number})."
        )
        if existing is None:
            record = ApplicationTrackingRecord(
                application_id=sub.application_id,
                citizen_id=user.id,
                tracking_reference=sub.reference_number,
                submission_date=sub.submission_date,
                tracking_source=TrackingSourceEnum.CITIZEN_REPORTED.value,
                verification_status=TrackingVerificationEnum.CITIZEN_REPORTED.value,
                current_status=TrackingStatusEnum.SUBMITTED.value,
                status_description=desc,
            )
            self.tracking_repo.create_tracking(record)
            self.tracking_repo.add_history(
                ApplicationStatusHistory(
                    application_id=sub.application_id,
                    previous_status=None,
                    new_status=TrackingStatusEnum.SUBMITTED.value,
                    event_title="Citizen-Reported Portal Submission Recorded",
                    status_description=desc,
                    update_source=TrackingSourceEnum.CITIZEN_REPORTED.value,
                    verification_status=TrackingVerificationEnum.CITIZEN_REPORTED.value,
                    updated_by=user.id,
                    updated_at=sub.submission_date,
                )
            )
            scheme_name = sub.scheme.scheme_name if sub.scheme else "Government Scheme"
            self.notif_service.create_event_notification(
                citizen_id=user.id,
                application_id=sub.application_id,
                title=f"Submission Recorded: {scheme_name}",
                message=f"Recorded official portal reference {sub.reference_number} for tracking.",
                notification_type="STATUS_UPDATE",
            )
        else:
            existing.tracking_reference = sub.reference_number
            existing.submission_date = sub.submission_date
            self.tracking_repo.save_tracking(existing)

    async def record_submission(
        self,
        *,
        user: User,
        application_id: UUID,
        reference_number: str,
        submission_date: datetime,
        portal_name: str,
        submission_notes: str | None = None,
        acknowledgement_file: UploadFile | None = None,
    ) -> SubmissionRecordResponse:
        app_obj = self._require_owned_application(user, application_id)
        if app_obj.status != ApplicationStatusEnum.CONFIRMED.value:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Only applications reviewed and confirmed in Application Prep can be recorded as submitted.",
            )

        existing = self.sub_repo.get_by_application_and_citizen(application_id, user.id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Submission details have already been recorded for this application. Use update to modify.",
            )

        try:
            clean_ref, ref_dt, clean_portal, clean_notes = validate_submission_fields(
                reference_number=reference_number,
                submission_date=submission_date,
                portal_name=portal_name,
                submission_notes=submission_notes,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc

        ack_doc_id = await self._store_acknowledgement_if_provided(
            user=user,
            reference_number=clean_ref,
            acknowledgement_file=acknowledgement_file,
        )

        _, _, portal_url, _ = extract_verified_portal_details(
            app_obj.scheme,
            self.settings.approved_domains_list,
        )
        now = datetime.now(timezone.utc)

        sub = ApplicationSubmission(
            application_id=app_obj.id,
            citizen_id=user.id,
            scheme_id=app_obj.scheme_id,
            portal_name=clean_portal,
            portal_url=portal_url,
            reference_number=clean_ref,
            submission_date=ref_dt,
            acknowledgement_file_id=ack_doc_id,
            submission_notes=clean_notes,
            submission_recorded_at=now,
            confirmation_source=SubmissionConfirmationSourceEnum.CITIZEN_REPORTED.value,
        )
        saved = self.sub_repo.create(sub)
        self._sync_to_module9_tracking(user=user, sub=saved)
        logger.info("Citizen-reported submission recorded: app_id=%s", application_id)
        return _to_submission_response(saved)

    def get_submission_record(
        self,
        *,
        user: User,
        application_id: UUID,
    ) -> SubmissionRecordResponse:
        self._require_owned_application(user, application_id)
        sub = self.sub_repo.get_by_application_and_citizen(application_id, user.id)
        if not sub:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No submission record found for this application.",
            )
        return _to_submission_response(sub)

    async def update_submission_record(
        self,
        *,
        user: User,
        application_id: UUID,
        reference_number: str,
        submission_date: datetime,
        portal_name: str,
        submission_notes: str | None = None,
        acknowledgement_file: UploadFile | None = None,
    ) -> SubmissionRecordResponse:
        self._require_owned_application(user, application_id)
        sub = self.sub_repo.get_by_application_and_citizen(application_id, user.id)
        if not sub:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No submission record found for this application.",
            )

        try:
            clean_ref, ref_dt, clean_portal, clean_notes = validate_submission_fields(
                reference_number=reference_number,
                submission_date=submission_date,
                portal_name=portal_name,
                submission_notes=submission_notes,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc

        ack_doc_id = await self._store_acknowledgement_if_provided(
            user=user,
            reference_number=clean_ref,
            acknowledgement_file=acknowledgement_file,
        )
        if ack_doc_id is not None:
            sub.acknowledgement_file_id = ack_doc_id

        sub.reference_number = clean_ref
        sub.submission_date = ref_dt
        sub.portal_name = clean_portal
        sub.submission_notes = clean_notes
        sub.confirmation_source = SubmissionConfirmationSourceEnum.CITIZEN_REPORTED.value

        saved = self.sub_repo.save(sub)
        self._sync_to_module9_tracking(user=user, sub=saved)
        return _to_submission_response(saved)

    def admin_update_scheme_portal(
        self,
        *,
        scheme_id: UUID,
        official_url: str,
        application_procedure: str | None = None,
    ) -> dict[str, str]:
        scheme = self.scheme_repo.get_by_id(scheme_id)
        if not scheme:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Government scheme not found.",
            )
        parsed = urlparse(official_url.strip())
        host = (parsed.hostname or "").lower()
        if not any(host == d or host.endswith(f".{d}") for d in self.settings.approved_domains_list):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Official portal URL must belong to an approved government domain.",
            )
        scheme.official_url = official_url.strip()
        if application_procedure is not None and application_procedure.strip():
            scheme.application_procedure = " ".join(application_procedure.strip().split())
        self.scheme_repo.db.add(scheme)
        self.scheme_repo.db.commit()
        return {"message": "Scheme portal information updated successfully."}
