import logging
from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings
from app.models.citizen_document import CitizenDocument
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.schemas.citizen_document import (
    CitizenDocumentDetailResponse,
    CitizenDocumentListResponse,
    CitizenDocumentResponse,
    CitizenDocumentUpdateRequest,
    DocumentStatusEnum,
    DocumentTypeEnum,
    DocumentVerificationRecordOutput,
    clean_optional_str,
)
from app.services.file_storage_service import (
    FileStorageBackend,
    get_file_storage_service,
    validate_uploaded_file,
)

logger = logging.getLogger(__name__)


def resolve_effective_status(document: CitizenDocument, today: date | None = None) -> tuple[str, bool]:
    """
    Evaluate whether a document has passed its expiry date without letting
    expired documents remain valid.
    """
    ref_today = today or date.today()
    is_expired = bool(document.expiry_date and document.expiry_date < ref_today)
    if is_expired and document.status not in {
        DocumentStatusEnum.REJECTED.value,
        DocumentStatusEnum.NEEDS_REPLACEMENT.value,
    }:
        return DocumentStatusEnum.EXPIRED.value, True
    return document.status, is_expired


def to_document_response(document: CitizenDocument) -> CitizenDocumentResponse:
    effective_status, is_expired = resolve_effective_status(document)
    latest_rejection = None
    for v in document.verifications or []:
        if v.verification_status in {
            DocumentStatusEnum.REJECTED.value,
            DocumentStatusEnum.NEEDS_REPLACEMENT.value,
        } and v.rejection_reason:
            latest_rejection = v.rejection_reason
            break

    return CitizenDocumentResponse(
        id=document.id,
        user_id=document.user_id,
        document_type=document.document_type,
        document_title=document.document_title,
        original_filename=document.original_filename,
        mime_type=document.mime_type,
        file_size=document.file_size,
        issuing_authority=document.issuing_authority,
        issue_date=document.issue_date,
        expiry_date=document.expiry_date,
        description=document.description,
        status=effective_status,
        is_expired=is_expired,
        latest_rejection_reason=latest_rejection,
        uploaded_at=document.uploaded_at,
        updated_at=document.updated_at,
    )


def to_document_detail_response(document: CitizenDocument) -> CitizenDocumentDetailResponse:
    base = to_document_response(document)
    history = [
        DocumentVerificationRecordOutput.model_validate(v)
        for v in (document.verifications or [])
    ]
    return CitizenDocumentDetailResponse(
        **base.model_dump(),
        verification_history=history,
    )


class DocumentService:
    """Business logic for private citizen document uploads, updates, downloads, and deletion."""

    def __init__(
        self,
        doc_repo: DocumentRepository,
        storage: FileStorageBackend | None = None,
        ocr_service=None,
    ) -> None:
        self.doc_repo = doc_repo
        self.storage = storage or get_file_storage_service()
        self.ocr_service = ocr_service

    def _run_backend_ocr_silently(self, *, user: User, document_id: UUID) -> None:
        """Delegate uploaded document OCR extraction and DB storage to DocumentAgent."""
        try:
            from app.agents.document_autofill import run_document_agent

            run_document_agent(
                db=self.doc_repo.db,
                user=user,
                document_id=document_id,
                storage=self.storage,
                ocr_service=self.ocr_service,
            )
        except Exception as exc:
            logger.warning(
                "DocumentAgent background extraction skipped for doc_id=%s: %s",
                document_id,
                exc,
            )

    def _validate_dates(self, issue_date: date | None, expiry_date: date | None) -> None:
        if issue_date and issue_date > date.today():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Issue date cannot be in the future.",
            )
        if issue_date and expiry_date and expiry_date < issue_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Expiry date cannot be earlier than issue date.",
            )

    def _sync_expiry_if_needed(self, document: CitizenDocument) -> CitizenDocument:
        effective_status, _ = resolve_effective_status(document)
        if effective_status != document.status:
            document.status = effective_status
            return self.doc_repo.save(document)
        return document

    async def upload_document(
        self,
        *,
        user: User,
        file: UploadFile,
        document_type: DocumentTypeEnum,
        document_title: str,
        issuing_authority: str | None = None,
        issue_date: date | None = None,
        expiry_date: date | None = None,
        description: str | None = None,
    ) -> CitizenDocumentDetailResponse:
        clean_title = " ".join((document_title or "").strip().split())
        if len(clean_title) < 2 or len(clean_title) > 200:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Document title must be between 2 and 200 characters.",
            )

        if document_type == DocumentTypeEnum.AADHAAR_CARD:
            issue_date = None
            expiry_date = None

        self._validate_dates(issue_date, expiry_date)
        raw_bytes = await file.read()
        validated = validate_uploaded_file(
            filename=file.filename or "document",
            declared_mime_type=file.content_type,
            content=raw_bytes,
            settings=get_settings(),
        )

        storage_key = self.storage.save_private_file(
            user_id=str(user.id),
            extension=validated.extension,
            content=validated.content,
        )

        initial_status = (
            DocumentStatusEnum.EXPIRED.value
            if expiry_date and expiry_date < date.today()
            else DocumentStatusEnum.PENDING_VERIFICATION.value
        )

        doc = CitizenDocument(
            user_id=user.id,
            document_type=document_type.value,
            document_title=clean_title,
            storage_key=storage_key,
            original_filename=validated.sanitized_filename,
            mime_type=validated.mime_type,
            file_size=validated.file_size,
            issuing_authority=clean_optional_str(issuing_authority, 200),
            issue_date=issue_date,
            expiry_date=expiry_date,
            description=clean_optional_str(description, 1000),
            status=initial_status,
        )
        saved = self.doc_repo.create(doc)
        logger.info("Document uploaded: doc_id=%s type=%s", saved.id, saved.document_type)
        self._run_backend_ocr_silently(user=user, document_id=saved.id)
        return to_document_detail_response(saved)

    def list_my_documents(
        self,
        *,
        user: User,
        document_type: str | None = None,
        status_filter: str | None = None,
        search: str | None = None,
    ) -> CitizenDocumentListResponse:
        all_docs = self.doc_repo.list_by_user(user.id)
        synced_all = [self._sync_expiry_if_needed(d) for d in all_docs]

        summary = {
            "total": len(synced_all),
            "uploaded": sum(1 for d in synced_all if d.status == DocumentStatusEnum.UPLOADED.value),
            "pending": sum(
                1
                for d in synced_all
                if d.status in {DocumentStatusEnum.PENDING_VERIFICATION.value, DocumentStatusEnum.UPLOADED.value}
            ),
            "verified": sum(1 for d in synced_all if d.status == DocumentStatusEnum.VERIFIED.value),
            "rejected": sum(
                1
                for d in synced_all
                if d.status in {DocumentStatusEnum.REJECTED.value, DocumentStatusEnum.NEEDS_REPLACEMENT.value}
            ),
            "expired": sum(1 for d in synced_all if d.status == DocumentStatusEnum.EXPIRED.value),
        }

        filtered = self.doc_repo.list_by_user(
            user.id,
            document_type=document_type,
            status=status_filter,
            search=search,
        )
        return CitizenDocumentListResponse(
            items=[to_document_response(d) for d in filtered],
            summary=summary,
        )

    def get_my_document(self, *, user: User, document_id: UUID) -> CitizenDocumentDetailResponse:
        doc = self.doc_repo.get_by_id_and_user(document_id, user.id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )
        doc = self._sync_expiry_if_needed(doc)
        return to_document_detail_response(doc)

    def download_my_document(
        self,
        *,
        user: User,
        document_id: UUID,
    ) -> tuple[bytes, str, str]:
        doc = self.doc_repo.get_by_id_and_user(document_id, user.id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )
        file_bytes = self.storage.read_private_file(doc.storage_key)
        return file_bytes, doc.mime_type, doc.original_filename

    async def update_my_document(
        self,
        *,
        user: User,
        document_id: UUID,
        metadata: CitizenDocumentUpdateRequest,
        replacement_file: UploadFile | None = None,
    ) -> CitizenDocumentDetailResponse:
        doc = self.doc_repo.get_by_id_and_user(document_id, user.id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        fields_set = metadata.model_fields_set
        if "document_type" in fields_set and metadata.document_type is not None:
            doc.document_type = metadata.document_type.value
        if "document_title" in fields_set and metadata.document_title is not None:
            doc.document_title = metadata.document_title
        if "issuing_authority" in fields_set:
            doc.issuing_authority = metadata.issuing_authority
        if "issue_date" in fields_set:
            doc.issue_date = metadata.issue_date
        if "expiry_date" in fields_set:
            doc.expiry_date = metadata.expiry_date
        if "description" in fields_set:
            doc.description = metadata.description

        if doc.document_type == DocumentTypeEnum.AADHAAR_CARD.value:
            doc.issue_date = None
            doc.expiry_date = None

        self._validate_dates(doc.issue_date, doc.expiry_date)

        if replacement_file is not None:
            raw_bytes = await replacement_file.read()
            validated = validate_uploaded_file(
                filename=replacement_file.filename or "document",
                declared_mime_type=replacement_file.content_type,
                content=raw_bytes,
                settings=get_settings(),
            )
            old_key = doc.storage_key
            new_key = self.storage.save_private_file(
                user_id=str(user.id),
                extension=validated.extension,
                content=validated.content,
            )
            self.storage.delete_private_file(old_key)

            doc.storage_key = new_key
            doc.original_filename = validated.sanitized_filename
            doc.mime_type = validated.mime_type
            doc.file_size = validated.file_size
            doc.uploaded_at = datetime.now(timezone.utc)
            doc.status = (
                DocumentStatusEnum.EXPIRED.value
                if doc.expiry_date and doc.expiry_date < date.today()
                else DocumentStatusEnum.PENDING_VERIFICATION.value
            )
        else:
            effective_status, is_expired = resolve_effective_status(doc)
            if is_expired:
                doc.status = DocumentStatusEnum.EXPIRED.value
            elif doc.status == DocumentStatusEnum.EXPIRED.value and not is_expired:
                # Expiry date updated to a valid future date -> back to pending verification
                doc.status = DocumentStatusEnum.PENDING_VERIFICATION.value
            else:
                doc.status = effective_status

        updated = self.doc_repo.save(doc)
        logger.info("Document updated: doc_id=%s", updated.id)
        if replacement_file is not None or "document_type" in fields_set:
            self._run_backend_ocr_silently(user=user, document_id=updated.id)
        return to_document_detail_response(updated)

    def delete_my_document(self, *, user: User, document_id: UUID) -> None:
        doc = self.doc_repo.get_by_id_and_user(document_id, user.id)
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )
        storage_key = doc.storage_key
        self.doc_repo.delete(doc)
        self.storage.delete_private_file(storage_key)
        logger.info("Document deleted: doc_id=%s", document_id)
