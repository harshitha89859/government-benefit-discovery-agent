from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_admin_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.user import User
from app.repositories.application_repository import ApplicationRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.document_requirement_repository import DocumentRequirementRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.scheme_repository import SchemeRepository
from app.repositories.submission_repository import SubmissionRepository
from app.repositories.tracking_repository import TrackingRepository
from app.schemas.auth import MessageResponse
from app.schemas.submission import (
    AdminPortalUpdateRequest,
    ApplicationReadinessResponse,
    OfficialPortalInfoResponse,
    ReadyApplicationItemResponse,
    SubmissionRecordResponse,
)
from app.services.file_storage_service import get_file_storage_service
from app.services.submission_service import SubmissionService

router = APIRouter(prefix="/submission", tags=["Application Submission"])


def _get_submission_service(db: Session = Depends(get_db)) -> SubmissionService:
    return SubmissionService(
        sub_repo=SubmissionRepository(db),
        app_repo=ApplicationRepository(db),
        scheme_repo=SchemeRepository(db),
        doc_repo=DocumentRepository(db),
        doc_req_repo=DocumentRequirementRepository(db),
        tracking_repo=TrackingRepository(db),
        notif_repo=NotificationRepository(db),
        storage=get_file_storage_service(),
        settings=get_settings(),
    )


def _parse_iso_datetime(raw_value: str) -> datetime:
    cleaned = (raw_value or "").strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Submission date is required.",
        )
    # Support YYYY-MM-DD or full ISO-8601 strings cleanly
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(cleaned)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid submission date format. Use YYYY-MM-DD or ISO-8601 timestamp.",
        ) from exc


async def _parse_submission_payload(
    request: Request,
) -> tuple[str, datetime, str, str | None, UploadFile | None]:
    content_type = (request.headers.get("content-type") or "").lower()
    if "multipart/form-data" in content_type:
        form = await request.form()
        ref_no = str(form.get("reference_number") or "")
        raw_date = str(form.get("submission_date") or "")
        portal_name = str(form.get("portal_name") or "")
        notes = form.get("submission_notes")
        notes_str = str(notes) if notes is not None else None
        maybe_file = form.get("acknowledgement_file")
        ack_file = maybe_file if hasattr(maybe_file, "read") and getattr(maybe_file, "filename", None) else None
        return ref_no, _parse_iso_datetime(raw_date), portal_name, notes_str, ack_file

    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload.",
        ) from exc

    if not isinstance(body, dict):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Expected JSON object.")

    return (
        str(body.get("reference_number") or ""),
        _parse_iso_datetime(str(body.get("submission_date") or "")),
        str(body.get("portal_name") or ""),
        body.get("submission_notes"),
        None,
    )


@router.get(
    "/ready-applications",
    response_model=list[ReadyApplicationItemResponse],
    status_code=status.HTTP_200_OK,
    summary="List citizen's Module 7 applications with submission readiness status",
)
def list_ready_applications(
    current_user: User = Depends(get_current_user),
    service: SubmissionService = Depends(_get_submission_service),
) -> list[ReadyApplicationItemResponse]:
    """List applications prepared in Module 7 along with readiness & submission flags."""
    return service.list_ready_applications(user=current_user)


@router.get(
    "/{application_id}/readiness",
    response_model=ApplicationReadinessResponse,
    status_code=status.HTTP_200_OK,
    summary="Validate application fields, confirmation, and Module 5 documents before submission",
)
def get_application_readiness(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    service: SubmissionService = Depends(_get_submission_service),
) -> ApplicationReadinessResponse:
    """Evaluate detailed submission readiness for a citizen's Module 7 application."""
    return service.get_readiness(user=current_user, application_id=application_id)


@router.get(
    "/{application_id}/portal",
    response_model=OfficialPortalInfoResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve verified official government portal URL and submission instructions",
)
def get_official_portal_info(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    service: SubmissionService = Depends(_get_submission_service),
) -> OfficialPortalInfoResponse:
    """Return official portal details without inventing URLs."""
    return service.get_portal_info(user=current_user, application_id=application_id)


@router.post(
    "/{application_id}/record",
    response_model=SubmissionRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record citizen-reported official portal submission details and optional receipt",
)
async def record_submission_details(
    application_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: SubmissionService = Depends(_get_submission_service),
) -> SubmissionRecordResponse:
    """Save citizen-reported portal reference number, submission date, and private acknowledgement receipt."""
    ref_no, sub_dt, portal_name, notes, ack_file = await _parse_submission_payload(request)
    return await service.record_submission(
        user=current_user,
        application_id=application_id,
        reference_number=ref_no,
        submission_date=sub_dt,
        portal_name=portal_name,
        submission_notes=notes,
        acknowledgement_file=ack_file,
    )


@router.get(
    "/{application_id}/record",
    response_model=SubmissionRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve recorded submission summary for an application",
)
def get_submission_record(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    service: SubmissionService = Depends(_get_submission_service),
) -> SubmissionRecordResponse:
    """Retrieve citizen's recorded submission confirmation summary."""
    return service.get_submission_record(user=current_user, application_id=application_id)


@router.put(
    "/{application_id}/record",
    response_model=SubmissionRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update previously recorded submission details or upload replacement receipt",
)
async def update_submission_record(
    application_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: SubmissionService = Depends(_get_submission_service),
) -> SubmissionRecordResponse:
    """Update citizen-reported submission fields safely without altering confirmation source."""
    ref_no, sub_dt, portal_name, notes, ack_file = await _parse_submission_payload(request)
    return await service.update_submission_record(
        user=current_user,
        application_id=application_id,
        reference_number=ref_no,
        submission_date=sub_dt,
        portal_name=portal_name,
        submission_notes=notes,
        acknowledgement_file=ack_file,
    )


@router.put(
    "/admin/schemes/{scheme_id}/portal",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Update verified official portal URL and instructions for a scheme (Admin only)",
)
def admin_update_scheme_portal(
    scheme_id: UUID,
    payload: AdminPortalUpdateRequest,
    admin_user: User = Depends(require_admin_user),
    service: SubmissionService = Depends(_get_submission_service),
) -> MessageResponse:
    """Allow authorized administrators to maintain official scheme portal information."""
    res = service.admin_update_scheme_portal(
        scheme_id=scheme_id,
        official_url=payload.official_url,
        application_procedure=payload.application_procedure,
    )
    return MessageResponse(message=res["message"])
