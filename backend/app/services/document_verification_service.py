import logging
from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status

from app.models.document_verification import DocumentVerification
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.schemas.citizen_document import (
    CitizenDocumentDetailResponse,
    DocumentStatusEnum,
    DocumentVerificationRecordOutput,
)
from app.schemas.document_verification import (
    AdminPendingDocumentItem,
    DocumentApproveRequest,
    DocumentRejectRequest,
)
from app.services.document_service import to_document_detail_response
from app.services.file_storage_service import FileStorageBackend, get_file_storage_service

logger = logging.getLogger(__name__)


class DocumentVerificationService:
    """Authorized administrator review workflow and audit logging for citizen documents."""

    def __init__(
        self,
        doc_repo: DocumentRepository,
        storage: FileStorageBackend | None = None,
    ) -> None:
        self.doc_repo = doc_repo
        self.storage = storage or get_file_storage_service()

    def list_pending_documents(self) -> list[AdminPendingDocumentItem]:
        pending_docs = self.doc_repo.list_pending_for_review()
        items: list[AdminPendingDocumentItem] = []
        for doc in pending_docs:
            citizen_name = doc.user.full_name if doc.user else "Citizen"
            items.append(
                AdminPendingDocumentItem(
                    id=doc.id,
                    user_id=doc.user_id,
                    citizen_name=citizen_name,
                    document_type=doc.document_type,
                    document_title=doc.document_title,
                    original_filename=doc.original_filename,
                    mime_type=doc.mime_type,
                    file_size=doc.file_size,
                    issuing_authority=doc.issuing_authority,
                    issue_date=doc.issue_date.isoformat() if doc.issue_date else None,
                    expiry_date=doc.expiry_date.isoformat() if doc.expiry_date else None,
                    status=doc.status,
                    uploaded_at=doc.uploaded_at,
                )
            )
        return items

    def get_document_for_review(self, document_id: UUID) -> CitizenDocumentDetailResponse:
        doc = self.doc_repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )
        return to_document_detail_response(doc)

    def read_document_for_admin_preview(self, document_id: UUID) -> tuple[bytes, str, str]:
        doc = self.doc_repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )
        file_bytes = self.storage.read_private_file(doc.storage_key)
        return file_bytes, doc.mime_type, doc.original_filename

    def approve_document(
        self,
        *,
        admin_user: User,
        document_id: UUID,
        payload: DocumentApproveRequest,
    ) -> CitizenDocumentDetailResponse:
        doc = self.doc_repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        if doc.expiry_date and doc.expiry_date < date.today():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot approve an expired document. Reject or request replacement instead.",
            )

        now = datetime.now(timezone.utc)
        audit = DocumentVerification(
            document_id=doc.id,
            reviewer_id=admin_user.id,
            verification_status=DocumentStatusEnum.VERIFIED.value,
            rejection_reason=None,
            reviewer_notes=payload.reviewer_notes,
            reviewed_at=now,
        )
        updated = self.doc_repo.add_verification_record(
            document=doc,
            verification=audit,
            new_status=DocumentStatusEnum.VERIFIED.value,
        )
        logger.info(
            "Document approved: doc_id=%s reviewer_id=%s",
            doc.id,
            admin_user.id,
        )
        return to_document_detail_response(updated)

    def reject_document(
        self,
        *,
        admin_user: User,
        document_id: UUID,
        payload: DocumentRejectRequest,
    ) -> CitizenDocumentDetailResponse:
        doc = self.doc_repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        new_status = (
            DocumentStatusEnum.NEEDS_REPLACEMENT.value
            if payload.needs_replacement
            else DocumentStatusEnum.REJECTED.value
        )
        now = datetime.now(timezone.utc)
        audit = DocumentVerification(
            document_id=doc.id,
            reviewer_id=admin_user.id,
            verification_status=new_status,
            rejection_reason=payload.rejection_reason,
            reviewer_notes=payload.reviewer_notes,
            reviewed_at=now,
        )
        updated = self.doc_repo.add_verification_record(
            document=doc,
            verification=audit,
            new_status=new_status,
        )
        logger.info(
            "Document rejected: doc_id=%s reviewer_id=%s status=%s",
            doc.id,
            admin_user.id,
            new_status,
        )
        return to_document_detail_response(updated)

    def get_verification_history(self, document_id: UUID) -> list[DocumentVerificationRecordOutput]:
        doc = self.doc_repo.get_by_id(document_id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )
        records = self.doc_repo.get_verification_history(document_id)
        return [DocumentVerificationRecordOutput.model_validate(r) for r in records]
