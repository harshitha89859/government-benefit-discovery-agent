from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.repositories.eligibility_assessment_repository import EligibilityAssessmentRepository
from app.repositories.eligibility_rule_repository import EligibilityRuleRepository
from app.repositories.scheme_repository import SchemeRepository
from app.schemas.eligibility_assessment import (
    AssessmentHistoryItem,
    AssessmentResponse,
    SchemeRequirementsResponse,
)
from app.services.eligibility_service import EligibilityService

router = APIRouter(prefix="/eligibility", tags=["Eligibility Analysis"])


def _get_eligibility_service(db: Session = Depends(get_db)) -> EligibilityService:
    return EligibilityService(
        db=db,
        scheme_repo=SchemeRepository(db),
        rule_repo=EligibilityRuleRepository(db),
        assessment_repo=EligibilityAssessmentRepository(db),
    )


@router.post(
    "/analyze/{scheme_id}",
    response_model=AssessmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Analyze authenticated citizen eligibility for a scheme",
)
def analyze_scheme_eligibility(
    scheme_id: UUID,
    current_user: User = Depends(get_current_user),
    service: EligibilityService = Depends(_get_eligibility_service),
) -> AssessmentResponse:
    """Run deterministic + LangGraph eligibility evaluation for the current citizen."""
    return service.analyze_eligibility(user=current_user, scheme_id=scheme_id)


@router.get(
    "/assessments",
    response_model=list[AssessmentHistoryItem],
    status_code=status.HTTP_200_OK,
    summary="List eligibility assessment history for current citizen",
)
def list_my_assessments(
    current_user: User = Depends(get_current_user),
    service: EligibilityService = Depends(_get_eligibility_service),
) -> list[AssessmentHistoryItem]:
    """Retrieve historical eligibility evaluations belonging strictly to the authenticated user."""
    return service.list_user_assessments(current_user)


@router.get(
    "/assessments/{assessment_id}",
    response_model=AssessmentResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve a specific eligibility assessment report",
)
def get_assessment_report(
    assessment_id: UUID,
    current_user: User = Depends(get_current_user),
    service: EligibilityService = Depends(_get_eligibility_service),
) -> AssessmentResponse:
    """Return a saved eligibility assessment owned by the authenticated citizen."""
    return service.get_assessment_for_user(user=current_user, assessment_id=assessment_id)


@router.get(
    "/schemes/{scheme_id}/requirements",
    response_model=SchemeRequirementsResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve structured eligibility requirements for a scheme",
)
def get_scheme_requirements(
    scheme_id: UUID,
    current_user: User = Depends(get_current_user),
    service: EligibilityService = Depends(_get_eligibility_service),
) -> SchemeRequirementsResponse:
    """Retrieve published eligibility criteria and source verification details for a scheme."""
    return service.get_scheme_requirements(scheme_id)


@router.post(
    "/assessments/{assessment_id}/refresh",
    response_model=AssessmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Re-evaluate an existing assessment against latest profile and rules",
)
def refresh_eligibility_assessment(
    assessment_id: UUID,
    current_user: User = Depends(get_current_user),
    service: EligibilityService = Depends(_get_eligibility_service),
) -> AssessmentResponse:
    """Re-run eligibility analysis using the latest citizen profile and rule version."""
    return service.refresh_assessment(user=current_user, assessment_id=assessment_id)
