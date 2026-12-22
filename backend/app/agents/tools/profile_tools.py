from typing import Any
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.repositories.profile_repository import ProfileRepository
from app.repositories.user_repository import UserRepository
from app.services.profile_service import ProfileService


class CitizenProfileToolInput(BaseModel):
    user_id: UUID


class CitizenProfileToolOutput(BaseModel):
    has_citizen_profile: bool
    citizen_context: dict[str, Any]
    missing_profile_fields: list[str]


def get_citizen_profile(db: Session, user_id: UUID) -> CitizenProfileToolOutput:
    """
    Read-only tool retrieving structured citizen profile data from Module 2
    and stripping PII (name, email, mobile, street address) before AI processing.
    """
    service = ProfileService(ProfileRepository(db), UserRepository(db))
    structured = service.get_structured_profile_for_user(user_id)

    if structured is None:
        return CitizenProfileToolOutput(
            has_citizen_profile=False,
            citizen_context={
                "state": None,
                "district": None,
                "age": None,
                "highest_qualification": None,
                "currently_studying": None,
                "occupation_category": None,
                "occupation": None,
                "employment_status": None,
                "income_category": None,
                "income_disclosure_status": "undisclosed",
                "family_member_count": 0,
                "has_dependents": False,
            },
            missing_profile_fields=[
                "date_of_birth",
                "state",
                "district",
                "highest_qualification",
                "occupation_category",
                "income_information",
            ],
        )

    missing: list[str] = []
    if not structured.education.highest_qualification:
        missing.append("highest_qualification")
    if not structured.occupation.occupation_category:
        missing.append("occupation_category")
    if (
        structured.income.income_disclosure_status != "prefer_not_to_disclose"
        and structured.income.annual_family_income is None
        and structured.income.income_category is None
    ):
        missing.append("income_information")

    # Anonymized AI context (no name, email, phone, DOB, or street address)
    context: dict[str, Any] = {
        "state": structured.location.state,
        "district": structured.location.district,
        "age": structured.personal.age,
        "highest_qualification": structured.education.highest_qualification,
        "current_education_status": structured.education.current_education_status,
        "currently_studying": structured.education.currently_studying,
        "occupation_category": structured.occupation.occupation_category,
        "occupation": structured.occupation.occupation,
        "employment_status": structured.occupation.employment_status,
        "income_category": structured.income.income_category,
        "income_disclosure_status": structured.income.income_disclosure_status,
        "annual_family_income_bracket": (
            "below_2_5_lakh"
            if structured.income.annual_family_income is not None
            and structured.income.annual_family_income <= 250000
            else "above_2_5_lakh"
            if structured.income.annual_family_income is not None
            else None
        ),
        "family_member_count": structured.family.member_count,
        "has_dependents": structured.family.dependent_count > 0,
        "family_relationships": sorted({m.relationship for m in structured.family.members}),
    }

    return CitizenProfileToolOutput(
        has_citizen_profile=True,
        citizen_context=context,
        missing_profile_fields=missing,
    )
