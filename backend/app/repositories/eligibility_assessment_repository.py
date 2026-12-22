from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.eligibility_assessment import EligibilityAssessment
from app.models.eligibility_assessment_detail import EligibilityAssessmentDetail


class EligibilityAssessmentRepository:
    """Database access layer for eligibility_assessments and detail rows."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_assessment(
        self,
        *,
        assessment: EligibilityAssessment,
        details: list[EligibilityAssessmentDetail],
    ) -> EligibilityAssessment:
        self.db.add(assessment)
        self.db.flush()
        for detail in details:
            detail.assessment_id = assessment.id
            self.db.add(detail)
        self.db.commit()
        return self.get_by_id_and_user(assessment.id, assessment.user_id)  # type: ignore[return-value]

    def list_by_user(self, user_id: UUID, limit: int = 50) -> list[EligibilityAssessment]:
        stmt = (
            select(EligibilityAssessment)
            .options(
                joinedload(EligibilityAssessment.scheme),
                joinedload(EligibilityAssessment.details),
            )
            .where(EligibilityAssessment.user_id == user_id)
            .order_by(EligibilityAssessment.evaluated_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).unique().all())

    def get_by_id_and_user(
        self,
        assessment_id: UUID,
        user_id: UUID,
    ) -> EligibilityAssessment | None:
        stmt = (
            select(EligibilityAssessment)
            .options(
                joinedload(EligibilityAssessment.scheme),
                joinedload(EligibilityAssessment.details),
            )
            .where(
                EligibilityAssessment.id == assessment_id,
                EligibilityAssessment.user_id == user_id,
            )
        )
        return self.db.scalar(stmt)
