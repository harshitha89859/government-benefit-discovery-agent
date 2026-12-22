from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.models.application_submission import ApplicationSubmission


class SubmissionRepository:
    """SQLAlchemy repository for official portal submission records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, record: ApplicationSubmission) -> ApplicationSubmission:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return self.get_by_application_and_citizen(record.application_id, record.citizen_id) or record

    def save(self, record: ApplicationSubmission) -> ApplicationSubmission:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return self.get_by_application_and_citizen(record.application_id, record.citizen_id) or record

    def get_by_application_and_citizen(
        self,
        application_id: UUID,
        citizen_id: UUID,
    ) -> ApplicationSubmission | None:
        return (
            self.db.query(ApplicationSubmission)
            .options(
                joinedload(ApplicationSubmission.scheme),
                joinedload(ApplicationSubmission.acknowledgement_file),
            )
            .filter(
                ApplicationSubmission.application_id == application_id,
                ApplicationSubmission.citizen_id == citizen_id,
            )
            .first()
        )

    def list_by_citizen(self, citizen_id: UUID) -> list[ApplicationSubmission]:
        return (
            self.db.query(ApplicationSubmission)
            .options(
                joinedload(ApplicationSubmission.scheme),
                joinedload(ApplicationSubmission.acknowledgement_file),
            )
            .filter(ApplicationSubmission.citizen_id == citizen_id)
            .order_by(ApplicationSubmission.submission_recorded_at.desc())
            .all()
        )
