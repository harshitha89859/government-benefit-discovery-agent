from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.citizen_document import CitizenDocument
from app.models.document_verification import DocumentVerification


class DocumentRepository:
    """Database access layer for citizen_documents and verification audit records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, document: CitizenDocument) -> CitizenDocument:
        self.db.add(document)
        self.db.commit()
        return self.get_by_id(document.id)  # type: ignore[return-value]

    def save(self, document: CitizenDocument) -> CitizenDocument:
        self.db.add(document)
        self.db.commit()
        return self.get_by_id(document.id)  # type: ignore[return-value]

    def delete(self, document: CitizenDocument) -> None:
        self.db.delete(document)
        self.db.commit()

    def get_by_id(self, document_id: UUID) -> CitizenDocument | None:
        stmt = (
            select(CitizenDocument)
            .options(
                joinedload(CitizenDocument.verifications),
                joinedload(CitizenDocument.user),
            )
            .where(CitizenDocument.id == document_id)
        )
        return self.db.scalar(stmt)

    def get_by_id_and_user(
        self,
        document_id: UUID,
        user_id: UUID,
    ) -> CitizenDocument | None:
        stmt = (
            select(CitizenDocument)
            .options(joinedload(CitizenDocument.verifications))
            .where(
                CitizenDocument.id == document_id,
                CitizenDocument.user_id == user_id,
            )
        )
        return self.db.scalar(stmt)

    def list_by_user(
        self,
        user_id: UUID,
        *,
        document_type: str | None = None,
        status: str | None = None,
        search: str | None = None,
    ) -> list[CitizenDocument]:
        stmt = (
            select(CitizenDocument)
            .options(joinedload(CitizenDocument.verifications))
            .where(CitizenDocument.user_id == user_id)
        )
        if document_type:
            stmt = stmt.where(CitizenDocument.document_type == document_type.strip().lower())
        if status:
            stmt = stmt.where(CitizenDocument.status == status.strip().lower())
        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                CitizenDocument.document_title.ilike(term)
                | CitizenDocument.document_type.ilike(term)
                | CitizenDocument.issuing_authority.ilike(term)
            )

        stmt = stmt.order_by(CitizenDocument.uploaded_at.desc())
        return list(self.db.scalars(stmt).unique().all())

    def list_pending_for_review(self) -> list[CitizenDocument]:
        stmt = (
            select(CitizenDocument)
            .options(
                joinedload(CitizenDocument.user),
                joinedload(CitizenDocument.verifications),
            )
            .where(CitizenDocument.status.in_(["pending_verification", "uploaded"]))
            .order_by(CitizenDocument.uploaded_at.asc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def add_verification_record(
        self,
        *,
        document: CitizenDocument,
        verification: DocumentVerification,
        new_status: str,
    ) -> CitizenDocument:
        document.status = new_status
        self.db.add(document)
        self.db.add(verification)
        self.db.commit()
        return self.get_by_id(document.id)  # type: ignore[return-value]

    def get_verification_history(self, document_id: UUID) -> list[DocumentVerification]:
        stmt = (
            select(DocumentVerification)
            .where(DocumentVerification.document_id == document_id)
            .order_by(DocumentVerification.reviewed_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def count_by_user(self, user_id: UUID) -> int:
        stmt = select(func.count(CitizenDocument.id)).where(CitizenDocument.user_id == user_id)
        return int(self.db.scalar(stmt) or 0)
