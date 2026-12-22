from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin_user
from app.database.session import get_db
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.schemas.citizen_document import (
    CitizenDocumentDetailResponse,
    DocumentVerificationRecordOutput,
)
from app.schemas.document_verification import (
    AdminPendingDocumentItem,
    DocumentApproveRequest,
    DocumentRejectRequest,
)
from app.services.document_verification_service import DocumentVerificationService
from app.services.file_storage_service import get_file_storage_service

router = APIRouter(prefix="/admin/documents", tags=["Admin Document Verification"])


def _get_verification_service(db: Session = Depends(get_db)) -> DocumentVerificationService:
    return DocumentVerificationService(DocumentRepository(db), get_file_storage_service())


@router.get(
    "/pending",
    response_model=list[AdminPendingDocumentItem],
    status_code=status.HTTP_200_OK,
    summary="List documents awaiting administrator verification",
)
def list_pending_documents(
    admin_user: User = Depends(require_admin_user),
    service: DocumentVerificationService = Depends(_get_verification_service),
) -> list[AdminPendingDocumentItem]:
    """Retrieve all citizen documents pending verification (Admin only)."""
    return service.list_pending_documents()


@router.get(
    "/{document_id}",
    response_model=CitizenDocumentDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Inspect citizen document metadata and audit history (Admin only)",
)
def get_document_for_review(
    document_id: UUID,
    admin_user: User = Depends(require_admin_user),
    service: DocumentVerificationService = Depends(_get_verification_service),
) -> CitizenDocumentDetailResponse:
    """Retrieve full document details for authorized admin verification."""
    return service.get_document_for_review(document_id)


@router.get(
    "/{document_id}/download",
    status_code=status.HTTP_200_OK,
    summary="Stream private document preview for authorized admin reviewer",
)
def preview_document_for_admin(
    document_id: UUID,
    admin_user: User = Depends(require_admin_user),
    service: DocumentVerificationService = Depends(_get_verification_service),
) -> Response:
    """Serve private document bytes securely to authorized admin reviewers."""
    content, mime_type, original_filename = service.read_document_for_admin_preview(document_id)
    return Response(
        content=content,
        media_type=mime_type,
        headers={
            "Content-Disposition": f'inline; filename="{original_filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.post(
    "/{document_id}/approve",
    response_model=CitizenDocumentDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Approve a citizen document (Admin only)",
)
def approve_document(
    document_id: UUID,
    payload: DocumentApproveRequest | None = None,
    admin_user: User = Depends(require_admin_user),
    service: DocumentVerificationService = Depends(_get_verification_service),
) -> CitizenDocumentDetailResponse:
    """Approve and mark a citizen document as Verified with audit trail entry."""
    return service.approve_document(
        admin_user=admin_user,
        document_id=document_id,
        payload=payload or DocumentApproveRequest(),
    )


@router.post(
    "/{document_id}/reject",
    response_model=CitizenDocumentDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Reject a citizen document with reason (Admin only)",
)
def reject_document(
    document_id: UUID,
    payload: DocumentRejectRequest,
    admin_user: User = Depends(require_admin_user),
    service: DocumentVerificationService = Depends(_get_verification_service),
) -> CitizenDocumentDetailResponse:
    """Reject a citizen document with a mandatory reason and audit trail entry."""
    return service.reject_document(
        admin_user=admin_user,
        document_id=document_id,
        payload=payload,
    )


@router.get(
    "/{document_id}/history",
    response_model=list[DocumentVerificationRecordOutput],
    status_code=status.HTTP_200_OK,
    summary="Retrieve verification audit history for a document (Admin only)",
)
def get_document_verification_history(
    document_id: UUID,
    admin_user: User = Depends(require_admin_user),
    service: DocumentVerificationService = Depends(_get_verification_service),
) -> list[DocumentVerificationRecordOutput]:
    """Return chronological verification audit log for a document."""
    return service.get_verification_history(document_id)
