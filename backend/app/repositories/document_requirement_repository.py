from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.scheme_document_requirement import SchemeDocumentRequirement


class DocumentRequirementRepository:
    """Database access layer for scheme_document_requirements."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_scheme(self, scheme_id: UUID) -> list[SchemeDocumentRequirement]:
        stmt = (
            select(SchemeDocumentRequirement)
            .where(SchemeDocumentRequirement.scheme_id == scheme_id)
            .order_by(
                SchemeDocumentRequirement.is_mandatory.desc(),
                SchemeDocumentRequirement.document_name.asc(),
            )
        )
        return list(self.db.scalars(stmt).all())

    def get_by_id(self, requirement_id: UUID) -> SchemeDocumentRequirement | None:
        stmt = select(SchemeDocumentRequirement).where(
            SchemeDocumentRequirement.id == requirement_id
        )
        return self.db.scalar(stmt)

    def create(self, requirement: SchemeDocumentRequirement) -> SchemeDocumentRequirement:
        self.db.add(requirement)
        self.db.commit()
        self.db.refresh(requirement)
        return requirement

    def save(self, requirement: SchemeDocumentRequirement) -> SchemeDocumentRequirement:
        self.db.add(requirement)
        self.db.commit()
        self.db.refresh(requirement)
        return requirement

    def delete(self, requirement: SchemeDocumentRequirement) -> None:
        self.db.delete(requirement)
        self.db.commit()
