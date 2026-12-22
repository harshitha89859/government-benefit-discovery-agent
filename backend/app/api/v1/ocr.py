from uuid import UUID

from fastapi import APIRouter, Body, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, limiter
from app.core.config import get_settings
from app.database.session import get_db
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.repositories.ocr_repository import OcrRepository
from app.schemas.ocr import (
    ConfirmedAutofillResponse,
    OcrConfirmRequest,
    OcrJobDetailResponse,
    OcrJobListResponse,
    OcrProcessRequest,
    OcrReviewUpdateRequest,
)
from app.services.file_storage_service import get_file_storage_service
from app.services.ocr_service import OcrService

router = APIRouter(prefix="/ocr", tags=["OCR Document Processing"])
settings = get_settings()


def _get_ocr_service(db: Session = Depends(get_db)) -> OcrService:
    return OcrService(
        doc_repo=DocumentRepository(db),
        ocr_repo=OcrRepository(db),
        storage=get_file_storage_service(),
        settings=get_settings(),
    )


@router.post(
    "/documents/{document_id}/process",
    response_model=OcrJobDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Run OCR extraction and structured field parsing on an uploaded document",
)
@limiter.limit(settings.RATE_LIMIT_OCR)
def process_document_ocr(
    request: Request,
    document_id: UUID,
    payload: OcrProcessRequest | None = Body(default=None),
    current_user: User = Depends(get_current_user),
    service: OcrService = Depends(_get_ocr_service),
) -> OcrJobDetailResponse:
    """Securely read a citizen's private document, run PyMuPDF/Tesseract OCR, and extract structured fields."""
    doc_type_override = (
        payload.document_type_override.value
        if payload and payload.document_type_override
        else None
    )
    use_llm = payload.use_llm_extraction if payload else None
    return service.process_document(
        user=current_user,
        document_id=document_id,
        document_type_override=doc_type_override,
        use_llm_override=use_llm,
    )


@router.get(
    "/jobs",
    response_model=OcrJobListResponse,
    status_code=status.HTTP_200_OK,
    summary="List OCR processing history for the authenticated citizen",
)
def list_my_ocr_jobs(
    current_user: User = Depends(get_current_user),
    service: OcrService = Depends(_get_ocr_service),
) -> OcrJobListResponse:
    """Retrieve OCR extraction history across all documents owned by the authenticated citizen."""
    return service.list_my_jobs(user=current_user)


@router.get(
    "/documents/{document_id}/history",
    response_model=OcrJobListResponse,
    status_code=status.HTTP_200_OK,
    summary="List OCR processing runs for a specific citizen document",
)
def list_document_ocr_history(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    service: OcrService = Depends(_get_ocr_service),
) -> OcrJobListResponse:
    """Retrieve OCR job history for a specific document owned by the authenticated citizen."""
    return service.list_document_history(user=current_user, document_id=document_id)


@router.get(
    "/jobs/{job_id}",
    response_model=OcrJobDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve full OCR result, extracted fields, validation flags, and citizen edits",
)
def get_ocr_job(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    service: OcrService = Depends(_get_ocr_service),
) -> OcrJobDetailResponse:
    """Retrieve detailed OCR extraction output for citizen review."""
    return service.get_job_detail(user=current_user, job_id=job_id)


@router.put(
    "/jobs/{job_id}/review",
    response_model=OcrJobDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Save citizen edits and manual entries for extracted OCR fields",
)
def save_ocr_review_draft(
    job_id: UUID,
    payload: OcrReviewUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: OcrService = Depends(_get_ocr_service),
) -> OcrJobDetailResponse:
    """Save citizen-corrected or missing fields cleanly while keeping raw OCR data distinct."""
    return service.save_review_draft(
        user=current_user,
        job_id=job_id,
        fields=payload.fields,
    )


@router.post(
    "/jobs/{job_id}/confirm",
    response_model=OcrJobDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Confirm reviewed structured data for Module 7 auto-fill",
)
def confirm_ocr_extracted_data(
    job_id: UUID,
    payload: OcrConfirmRequest,
    current_user: User = Depends(get_current_user),
    service: OcrService = Depends(_get_ocr_service),
) -> OcrJobDetailResponse:
    """Explicitly confirm reviewed structured document data without automatically overwriting CitizenProfile."""
    return service.confirm_extracted_data(
        user=current_user,
        job_id=job_id,
        fields=payload.fields,
        acknowledge_accuracy=payload.acknowledge_accuracy,
    )


@router.get(
    "/confirmed-data",
    response_model=ConfirmedAutofillResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve confirmed OCR structured records prepared for Module 7 auto-fill",
)
def get_confirmed_autofill_data(
    current_user: User = Depends(get_current_user),
    service: OcrService = Depends(_get_ocr_service),
) -> ConfirmedAutofillResponse:
    """Retrieve citizen-confirmed OCR fields for Module 7 Application Form Assistance and Auto-Fill."""
    return service.get_confirmed_autofill_data(user=current_user)
