from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin_user
from app.database.session import get_db
from app.models.user import User
from app.repositories.eligibility_assessment_repository import EligibilityAssessmentRepository
from app.repositories.eligibility_rule_repository import EligibilityRuleRepository
from app.repositories.scheme_repository import SchemeRepository
from app.schemas.auth import MessageResponse
from app.schemas.eligibility_rule import (
    EligibilityRuleCreateRequest,
    EligibilityRuleResponse,
    EligibilityRuleUpdateRequest,
)
from app.services.eligibility_service import EligibilityService

router = APIRouter(prefix="/admin/eligibility-rules", tags=["Admin Eligibility Rules"])


def _get_eligibility_service(db: Session = Depends(get_db)) -> EligibilityService:
    return EligibilityService(
        db=db,
        scheme_repo=SchemeRepository(db),
        rule_repo=EligibilityRuleRepository(db),
        assessment_repo=EligibilityAssessmentRepository(db),
    )


@router.post(
    "/",
    response_model=EligibilityRuleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a scheme eligibility rule (Admin only)",
)
def create_eligibility_rule(
    payload: EligibilityRuleCreateRequest,
    admin_user: User = Depends(require_admin_user),
    service: EligibilityService = Depends(_get_eligibility_service),
) -> EligibilityRuleResponse:
    """Create a structured eligibility criterion linked to a verified scheme."""
    return service.create_rule(payload)


@router.get(
    "/{scheme_id}",
    response_model=list[EligibilityRuleResponse],
    status_code=status.HTTP_200_OK,
    summary="List eligibility rules for a scheme (Admin only)",
)
def list_scheme_eligibility_rules(
    scheme_id: UUID,
    admin_user: User = Depends(require_admin_user),
    service: EligibilityService = Depends(_get_eligibility_service),
) -> list[EligibilityRuleResponse]:
    """Retrieve all eligibility rules (verified and pending) for a scheme."""
    return service.list_rules_for_scheme(scheme_id)


@router.put(
    "/{rule_id}",
    response_model=EligibilityRuleResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a scheme eligibility rule (Admin only)",
)
def update_eligibility_rule(
    rule_id: UUID,
    payload: EligibilityRuleUpdateRequest,
    admin_user: User = Depends(require_admin_user),
    service: EligibilityService = Depends(_get_eligibility_service),
) -> EligibilityRuleResponse:
    """Update a rule and increment its rule_version."""
    return service.update_rule(rule_id, payload)


@router.delete(
    "/{rule_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a scheme eligibility rule (Admin only)",
)
def delete_eligibility_rule(
    rule_id: UUID,
    admin_user: User = Depends(require_admin_user),
    service: EligibilityService = Depends(_get_eligibility_service),
) -> MessageResponse:
    """Delete an eligibility rule."""
    service.delete_rule(rule_id)
    return MessageResponse(message="Eligibility rule deleted successfully.")


@router.post(
    "/{rule_id}/verify",
    response_model=EligibilityRuleResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify a scheme eligibility rule (Admin only)",
)
def verify_eligibility_rule(
    rule_id: UUID,
    admin_user: User = Depends(require_admin_user),
    service: EligibilityService = Depends(_get_eligibility_service),
) -> EligibilityRuleResponse:
    """Mark a rule as verified with current UTC timestamp."""
    return service.verify_rule(rule_id)
