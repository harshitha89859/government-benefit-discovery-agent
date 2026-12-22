from uuid import UUID

from fastapi import APIRouter, Body, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.repositories.application_repository import ApplicationRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.document_requirement_repository import DocumentRequirementRepository
from app.repositories.ocr_repository import OcrRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.scheme_repository import SchemeRepository
from app.schemas.application import (
    ApplicationConfirmRequest,
    ApplicationDraftSaveRequest,
    ApplicationPreviewResponse,
    ApplicationStartRequest,
    CitizenApplicationDetailResponse,
    CitizenApplicationListResponse,
    SchemeApplicationFormResponse,
    SchemeFormSummaryResponse,
)
from app.schemas.auth import MessageResponse
from app.services.application_service import ApplicationService

router = APIRouter(prefix="/applications", tags=["Application Form & Auto-Fill"])


def _get_application_service(db: Session = Depends(get_db)) -> ApplicationService:
    return ApplicationService(
        app_repo=ApplicationRepository(db),
        scheme_repo=SchemeRepository(db),
        profile_repo=ProfileRepository(db),
        ocr_repo=OcrRepository(db),
        doc_repo=DocumentRepository(db),
        doc_req_repo=DocumentRequirementRepository(db),
    )


@router.get(
    "/forms",
    response_model=list[SchemeFormSummaryResponse],
    status_code=status.HTTP_200_OK,
    summary="List available scheme-specific application form definitions",
)
def list_scheme_forms(
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(_get_application_service),
) -> list[SchemeFormSummaryResponse]:
    """Retrieve all active schemes and their application preparation form summaries."""
    return service.list_available_forms()


@router.get(
    "/schemes/{scheme_id}/form",
    response_model=SchemeApplicationFormResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve scheme-specific application form sections, fields, and validation rules",
)
def get_scheme_form(
    scheme_id: UUID,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(_get_application_service),
) -> SchemeApplicationFormResponse:
    """Return structured scheme application form sections and fields."""
    return service.get_scheme_form(scheme_id)


@router.post(
    "/schemes/{scheme_id}/start",
    response_model=CitizenApplicationDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Start or resume an auto-filled application draft for a selected scheme",
)
def start_application_for_scheme(
    scheme_id: UUID,
    payload: ApplicationStartRequest | None = Body(default=None),
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(_get_application_service),
) -> CitizenApplicationDetailResponse:
    """Create or resume a citizen application pre-filled from Module 2 Profile and confirmed Module 6 OCR."""
    reuse = payload.reuse_existing_draft if payload is not None else True
    return service.start_or_resume_application(
        user=current_user,
        scheme_id=scheme_id,
        reuse_existing_draft=reuse,
    )


@router.get(
    "/",
    response_model=CitizenApplicationListResponse,
    status_code=status.HTTP_200_OK,
    summary="List authenticated citizen's saved and confirmed application drafts",
)
def list_my_applications(
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(_get_application_service),
) -> CitizenApplicationListResponse:
    """Retrieve citizen application preparation history."""
    return service.list_my_applications(user=current_user)


@router.get(
    "/{application_id}",
    response_model=CitizenApplicationDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get citizen application draft details, field values, sources, and validation summary",
)
def get_my_application(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(_get_application_service),
) -> CitizenApplicationDetailResponse:
    """Retrieve a single application owned by the authenticated citizen."""
    return service.get_application(user=current_user, application_id=application_id)


@router.post(
    "/{application_id}/autofill",
    response_model=CitizenApplicationDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh auto-filled fields from latest Citizen Profile and confirmed OCR data",
)
def refresh_application_autofill(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(_get_application_service),
) -> CitizenApplicationDetailResponse:
    """Populate remaining blank fields without overwriting citizen manual edits."""
    return service.refresh_autofill(user=current_user, application_id=application_id)


@router.put(
    "/{application_id}/draft",
    response_model=CitizenApplicationDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Save citizen edits and incomplete progress as draft",
)
def save_application_draft(
    application_id: UUID,
    payload: ApplicationDraftSaveRequest,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(_get_application_service),
) -> CitizenApplicationDetailResponse:
    """Save partial or completed application edits while preserving original profile and OCR data."""
    return service.save_draft(
        user=current_user,
        application_id=application_id,
        field_values=payload.field_values,
        save_as_status=payload.save_as_status.value if payload.save_as_status else None,
    )


@router.get(
    "/{application_id}/preview",
    response_model=ApplicationPreviewResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate structured application preview with completion %, missing fields, and document refs",
)
def preview_my_application(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(_get_application_service),
) -> ApplicationPreviewResponse:
    """Return full section-by-section application preview without external submission."""
    return service.get_application_preview(user=current_user, application_id=application_id)


@router.post(
    "/{application_id}/confirm",
    response_model=CitizenApplicationDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Validate and confirm application details (marks CONFIRMED for Module 8 without submitting)",
)
def confirm_my_application(
    application_id: UUID,
    payload: ApplicationConfirmRequest,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(_get_application_service),
) -> CitizenApplicationDetailResponse:
    """Require complete valid required fields and citizen responsibility acknowledgement."""
    return service.confirm_application(
        user=current_user,
        application_id=application_id,
        field_values=payload.field_values,
        acknowledge_responsibility=payload.acknowledge_responsibility,
    )


@router.delete(
    "/{application_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a prepared application draft",
)
def delete_my_application(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(_get_application_service),
) -> MessageResponse:
    """Delete an application owned by the authenticated citizen."""
    service.delete_application(user=current_user, application_id=application_id)
    return MessageResponse(message="Application draft deleted successfully.")
