from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.models.document_extracted_data import DocumentExtractedData
from app.models.document_ocr_job import DocumentOcrJob


class OcrRepository:
    """PostgreSQL/SQLAlchemy repository for OCR jobs and structured extracted data."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_job(self, job: DocumentOcrJob) -> DocumentOcrJob:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def save_job(self, job: DocumentOcrJob) -> DocumentOcrJob:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def create_extracted_data(self, record: DocumentExtractedData) -> DocumentExtractedData:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def save_extracted_data(self, record: DocumentExtractedData) -> DocumentExtractedData:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def get_job_by_id_and_user(self, job_id: UUID, user_id: UUID) -> DocumentOcrJob | None:
        return (
            self.db.query(DocumentOcrJob)
            .options(
                joinedload(DocumentOcrJob.extracted_record),
                joinedload(DocumentOcrJob.document),
            )
            .filter(DocumentOcrJob.id == job_id, DocumentOcrJob.user_id == user_id)
            .first()
        )

    def list_jobs_by_user(self, user_id: UUID, limit: int = 50) -> list[DocumentOcrJob]:
        return (
            self.db.query(DocumentOcrJob)
            .options(
                joinedload(DocumentOcrJob.extracted_record),
                joinedload(DocumentOcrJob.document),
            )
            .filter(DocumentOcrJob.user_id == user_id)
            .order_by(DocumentOcrJob.processed_at.desc())
            .limit(limit)
            .all()
        )

    def list_jobs_by_document_and_user(
        self,
        document_id: UUID,
        user_id: UUID,
    ) -> list[DocumentOcrJob]:
        return (
            self.db.query(DocumentOcrJob)
            .options(
                joinedload(DocumentOcrJob.extracted_record),
                joinedload(DocumentOcrJob.document),
            )
            .filter(
                DocumentOcrJob.document_id == document_id,
                DocumentOcrJob.user_id == user_id,
            )
            .order_by(DocumentOcrJob.processed_at.desc())
            .all()
        )

    def list_confirmed_by_user(self, user_id: UUID) -> list[DocumentExtractedData]:
        return (
            self.db.query(DocumentExtractedData)
            .options(joinedload(DocumentExtractedData.document))
            .filter(
                DocumentExtractedData.user_id == user_id,
                DocumentExtractedData.is_confirmed.is_(True),
            )
            .order_by(DocumentExtractedData.confirmed_at.desc())
            .all()
        )
