from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, Response, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, limiter
from app.core.config import get_settings
from app.database.session import get_db
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.schemas.auth import MessageResponse
from app.schemas.citizen_document import (
    CitizenDocumentDetailResponse,
    CitizenDocumentListResponse,
    CitizenDocumentUpdateRequest,
    DocumentTypeEnum,
)
from app.services.document_service import DocumentService
from app.services.file_storage_service import get_file_storage_service

router = APIRouter(prefix="/documents", tags=["Citizen Documents"])
settings = get_settings()


def _get_document_service(db: Session = Depends(get_db)) -> DocumentService:
    return DocumentService(DocumentRepository(db), get_file_storage_service())


def _parse_optional_date(raw_val: str | None, field_name: str) -> date | None:
    if raw_val is None or not raw_val.strip():
        return None
    try:
        return date.fromisoformat(raw_val.strip())
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid date format for {field_name}. Use YYYY-MM-DD.",
        ) from exc


@router.post(
    "/upload",
    response_model=CitizenDocumentDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a private citizen document",
)
@limiter.limit(settings.RATE_LIMIT_DOCUMENT_UPLOAD)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    document_type: DocumentTypeEnum = Form(...),
    document_title: str = Form(...),
    issuing_authority: str | None = Form(default=None),
    issue_date: str | None = Form(default=None),
    expiry_date: str | None = Form(default=None),
    description: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(_get_document_service),
) -> CitizenDocumentDetailResponse:
    """Validate and privately store an uploaded citizen document."""
    return await service.upload_document(
        user=current_user,
        file=file,
        document_type=document_type,
        document_title=document_title,
        issuing_authority=issuing_authority,
        issue_date=_parse_optional_date(issue_date, "issue_date"),
        expiry_date=_parse_optional_date(expiry_date, "expiry_date"),
        description=description,
    )


@router.get(
    "/",
    response_model=CitizenDocumentListResponse,
    status_code=status.HTTP_200_OK,
    summary="List authenticated citizen documents with summary counts",
)
def list_my_documents(
    document_type: str | None = Query(default=None, max_length=80),
    status_filter: str | None = Query(default=None, alias="status", max_length=40),
    search: str | None = Query(default=None, max_length=150),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(_get_document_service),
) -> CitizenDocumentListResponse:
    """Retrieve all documents uploaded by the authenticated citizen."""
    return service.list_my_documents(
        user=current_user,
        document_type=document_type,
        status_filter=status_filter,
        search=search,
    )


@router.get(
    "/{document_id}",
    response_model=CitizenDocumentDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get citizen document details and verification history",
)
def get_my_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(_get_document_service),
) -> CitizenDocumentDetailResponse:
    """Retrieve metadata and verification history for a document owned by the current citizen."""
    return service.get_my_document(user=current_user, document_id=document_id)


@router.get(
    "/{document_id}/download",
    status_code=status.HTTP_200_OK,
    summary="Download or preview an authenticated citizen's private document",
)
def download_my_document(
    document_id: UUID,
    inline: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(_get_document_service),
) -> Response:
    """Stream private file bytes after strict citizen ownership verification."""
    content, mime_type, original_filename = service.download_my_document(
        user=current_user,
        document_id=document_id,
    )
    disposition = "inline" if inline else "attachment"
    return Response(
        content=content,
        media_type=mime_type,
        headers={
            "Content-Disposition": f'{disposition}; filename="{original_filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.put(
    "/{document_id}",
    response_model=CitizenDocumentDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Update document metadata or upload a replacement file",
)
async def update_my_document(
    document_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(_get_document_service),
) -> CitizenDocumentDetailResponse:
    """Update citizen document metadata (JSON) or replace file + metadata (multipart/form-data)."""
    content_type = (request.headers.get("content-type") or "").lower()
    replacement_file: UploadFile | None = None

    if "multipart/form-data" in content_type:
        form = await request.form()
        raw_file = form.get("file")
        if raw_file is not None and hasattr(raw_file, "read") and getattr(raw_file, "filename", ""):
            replacement_file = raw_file  # type: ignore[assignment]

        payload_dict: dict = {}
        for key in ("document_type", "document_title", "issuing_authority", "description"):
            if key in form:
                val = form.get(key)
                payload_dict[key] = str(val) if val is not None else None
        for d_key in ("issue_date", "expiry_date"):
            if d_key in form:
                raw_d = form.get(d_key)
                payload_dict[d_key] = _parse_optional_date(
                    str(raw_d) if raw_d is not None else None,
                    d_key,
                )
        try:
            metadata = CitizenDocumentUpdateRequest.model_validate(payload_dict)
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=exc.errors()[0]["msg"]) from exc
    else:
        body = await request.json()
        if isinstance(body, dict) and "status" in body:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Citizens cannot modify document verification status directly.",
            )
        try:
            metadata = CitizenDocumentUpdateRequest.model_validate(body)
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=exc.errors()[0]["msg"]) from exc

    return await service.update_my_document(
        user=current_user,
        document_id=document_id,
        metadata=metadata,
        replacement_file=replacement_file,
    )


@router.delete(
    "/{document_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a citizen document and its private file",
)
def delete_my_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(_get_document_service),
) -> MessageResponse:
    """Delete an owned document record and purge its privately stored file."""
    service.delete_my_document(user=current_user, document_id=document_id)
    return MessageResponse(message="Document deleted successfully.")
