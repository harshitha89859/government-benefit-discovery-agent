import logging
from enum import Enum
from uuid import UUID

from fastapi import HTTPException, status

from app.models.citizen_profile import CitizenProfile
from app.models.user import User
from app.repositories.profile_repository import ProfileRepository
from app.repositories.user_repository import UserRepository
from app.schemas.family import calculate_age_from_dob
from app.schemas.profile import (
    CitizenProfileCreateRequest,
    CitizenProfilePatchRequest,
    CitizenProfileResponse,
    EducationInfoOutput,
    EducationStatusEnum,
    IncomeDisclosureEnum,
    IncomeInfoOutput,
    LocationInfoOutput,
    OccupationInfoOutput,
    PersonalInfoOutput,
    ProfileCompletionResponse,
    validate_completion_year_bounds,
)
from app.services.family_service import build_family_list_response

logger = logging.getLogger(__name__)

PROFILE_SECTION_WEIGHTS = {
    "personal": 20,
    "location": 20,
    "education": 20,
    "occupation": 20,
    "income": 20,
}

REQUIRED_NON_NULL_FIELDS = {"date_of_birth", "state", "district", "pincode"}


def _enum_value(val):
    return val.value if isinstance(val, Enum) else val


def calculate_profile_completion(profile: CitizenProfile | None) -> ProfileCompletionResponse:
    """
    Calculate dynamic completion status across citizen profile sections.

    Optional details (gender, marital status, organization, family members) and
    explicitly undisclosed income ('prefer_not_to_disclose') never penalize completion.
    """
    if profile is None:
        return ProfileCompletionResponse(
            has_profile=False,
            percentage=0,
            sections={
                "personal": "pending",
                "location": "pending",
                "education": "pending",
                "occupation": "pending",
                "income": "pending",
                "family": "optional",
            },
            completed_sections=0,
            total_applicable_sections=len(PROFILE_SECTION_WEIGHTS),
        )

    personal_done = profile.date_of_birth is not None
    location_done = bool(profile.state and profile.district and profile.pincode)
    education_done = profile.highest_qualification is not None
    occupation_done = profile.occupation_category is not None
    income_done = (
        profile.income_disclosure_status == IncomeDisclosureEnum.PREFER_NOT_TO_DISCLOSE.value
        or profile.annual_family_income is not None
        or profile.annual_personal_income is not None
        or profile.income_category is not None
    )
    family_status = "completed" if len(profile.family_members) > 0 else "optional"

    section_completion = {
        "personal": personal_done,
        "location": location_done,
        "education": education_done,
        "occupation": occupation_done,
        "income": income_done,
    }

    percentage = sum(
        weight
        for section, weight in PROFILE_SECTION_WEIGHTS.items()
        if section_completion[section]
    )
    completed_count = sum(1 for done in section_completion.values() if done)

    sections_status = {
        section: ("completed" if done else "pending")
        for section, done in section_completion.items()
    }
    sections_status["family"] = family_status

    return ProfileCompletionResponse(
        has_profile=True,
        percentage=percentage,
        sections=sections_status,
        completed_sections=completed_count,
        total_applicable_sections=len(PROFILE_SECTION_WEIGHTS),
    )


class ProfileService:
    """
    Business logic for Citizen Profile Management.

    Also exposes `get_structured_profile_for_user` for future AI modules
    (Modules 3, 4, 5, and 7) to consume normalized citizen data securely.
    """

    def __init__(
        self,
        profile_repo: ProfileRepository,
        user_repo: UserRepository,
    ) -> None:
        self.profile_repo = profile_repo
        self.user_repo = user_repo

    def _sync_permitted_account_fields(
        self,
        user: User,
        *,
        full_name: str | None,
        mobile_number: str | None,
    ) -> None:
        if full_name is not None:
            user.full_name = full_name
        if mobile_number is not None and mobile_number != user.mobile_number:
            existing = self.user_repo.get_by_mobile(mobile_number)
            if existing and existing.id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This mobile number is already associated with another account.",
                )
            user.mobile_number = mobile_number

    def _sync_module1_completion(self, user: User, percentage: int) -> None:
        if user.profile is not None:
            user.profile.profile_completion_percentage = percentage

    def create_profile(
        self,
        user: User,
        payload: CitizenProfileCreateRequest,
    ) -> CitizenProfileResponse:
        if self.profile_repo.get_by_user_id(user.id) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Citizen profile already exists for this account. Use PUT or PATCH to update it.",
            )

        self._sync_permitted_account_fields(
            user,
            full_name=payload.full_name,
            mobile_number=payload.mobile_number,
        )

        profile = CitizenProfile(
            user_id=user.id,
            date_of_birth=payload.date_of_birth,
            gender=_enum_value(payload.gender),
            marital_status=_enum_value(payload.marital_status),
            state=payload.state,
            district=payload.district,
            mandal=payload.mandal,
            village_or_city=payload.village_or_city,
            pincode=payload.pincode,
            residential_address=payload.residential_address,
            highest_qualification=_enum_value(payload.highest_qualification),
            current_education_status=_enum_value(payload.current_education_status),
            course_name=payload.course_name,
            institution_name=payload.institution_name,
            completion_year=payload.completion_year,
            currently_studying=payload.currently_studying,
            occupation_category=_enum_value(payload.occupation_category),
            occupation=payload.occupation,
            employment_status=_enum_value(payload.employment_status),
            organization_name=payload.organization_name,
            monthly_income=payload.monthly_income,
            annual_personal_income=payload.annual_personal_income,
            annual_family_income=payload.annual_family_income,
            income_source=_enum_value(payload.income_source),
            income_category=_enum_value(payload.income_category),
            income_disclosure_status=_enum_value(payload.income_disclosure_status),
        )
        completion = calculate_profile_completion(profile)
        profile.profile_completion = completion.percentage
        self._sync_module1_completion(user, completion.percentage)

        created = self.profile_repo.create(profile)
        logger.info("Citizen profile created for user_id=%s", user.id)
        return self.build_structured_response(created)

    def get_my_profile(self, user: User) -> CitizenProfileResponse:
        profile = self.profile_repo.get_by_user_id(user.id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Citizen profile has not been created yet.",
            )
        return self.build_structured_response(profile)

    def get_structured_profile_for_user(self, user_id: UUID) -> CitizenProfileResponse | None:
        """Reusable backend entry point for future AI modules (Modules 3, 4, 5, 7)."""
        profile = self.profile_repo.get_by_user_id(user_id)
        if not profile:
            return None
        return self.build_structured_response(profile)

    def update_profile_full(
        self,
        user: User,
        payload: CitizenProfileCreateRequest,
    ) -> CitizenProfileResponse:
        profile = self.profile_repo.get_by_user_id(user.id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Citizen profile has not been created yet.",
            )

        self._sync_permitted_account_fields(
            user,
            full_name=payload.full_name,
            mobile_number=payload.mobile_number,
        )

        profile.date_of_birth = payload.date_of_birth
        profile.gender = _enum_value(payload.gender)
        profile.marital_status = _enum_value(payload.marital_status)
        profile.state = payload.state
        profile.district = payload.district
        profile.mandal = payload.mandal
        profile.village_or_city = payload.village_or_city
        profile.pincode = payload.pincode
        profile.residential_address = payload.residential_address
        profile.highest_qualification = _enum_value(payload.highest_qualification)
        profile.current_education_status = _enum_value(payload.current_education_status)
        profile.course_name = payload.course_name
        profile.institution_name = payload.institution_name
        profile.completion_year = payload.completion_year
        profile.currently_studying = payload.currently_studying
        profile.occupation_category = _enum_value(payload.occupation_category)
        profile.occupation = payload.occupation
        profile.employment_status = _enum_value(payload.employment_status)
        profile.organization_name = payload.organization_name
        profile.monthly_income = payload.monthly_income
        profile.annual_personal_income = payload.annual_personal_income
        profile.annual_family_income = payload.annual_family_income
        profile.income_source = _enum_value(payload.income_source)
        profile.income_category = _enum_value(payload.income_category)
        profile.income_disclosure_status = _enum_value(payload.income_disclosure_status)

        completion = calculate_profile_completion(profile)
        profile.profile_completion = completion.percentage
        self._sync_module1_completion(user, completion.percentage)

        updated = self.profile_repo.save(profile)
        logger.info("Citizen profile replaced via PUT for user_id=%s", user.id)
        return self.build_structured_response(updated)

    def update_profile_partial(
        self,
        user: User,
        payload: CitizenProfilePatchRequest,
    ) -> CitizenProfileResponse:
        profile = self.profile_repo.get_by_user_id(user.id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Citizen profile has not been created yet.",
            )

        fields_set = payload.model_fields_set
        for required_field in REQUIRED_NON_NULL_FIELDS:
            if required_field in fields_set and getattr(payload, required_field) is None:
                raise HTTPException(
                    status_code=422,
                    detail=f"Field '{required_field}' is required and cannot be null.",
                )

        self._sync_permitted_account_fields(
            user,
            full_name=payload.full_name if "full_name" in fields_set else None,
            mobile_number=payload.mobile_number if "mobile_number" in fields_set else None,
        )

        profile_fields = [
            "date_of_birth",
            "gender",
            "marital_status",
            "state",
            "district",
            "mandal",
            "village_or_city",
            "pincode",
            "residential_address",
            "highest_qualification",
            "current_education_status",
            "course_name",
            "institution_name",
            "completion_year",
            "currently_studying",
            "occupation_category",
            "occupation",
            "employment_status",
            "organization_name",
            "monthly_income",
            "annual_personal_income",
            "annual_family_income",
            "income_source",
            "income_category",
            "income_disclosure_status",
        ]
        for field_name in profile_fields:
            if field_name in fields_set:
                value = getattr(payload, field_name)
                if field_name == "income_disclosure_status" and value is None:
                    raise HTTPException(
                        status_code=422,
                        detail="income_disclosure_status cannot be null.",
                    )
                setattr(profile, field_name, _enum_value(value))

        # Re-validate completion_year against merged education status
        merged_status = (
            EducationStatusEnum(profile.current_education_status)
            if profile.current_education_status
            else None
        )
        try:
            validate_completion_year_bounds(
                profile.completion_year,
                profile.currently_studying,
                merged_status,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        completion = calculate_profile_completion(profile)
        profile.profile_completion = completion.percentage
        self._sync_module1_completion(user, completion.percentage)

        updated = self.profile_repo.save(profile)
        logger.info("Citizen profile updated via PATCH for user_id=%s", user.id)
        return self.build_structured_response(updated)

    def get_completion_status(self, user: User) -> ProfileCompletionResponse:
        profile = self.profile_repo.get_by_user_id(user.id)
        return calculate_profile_completion(profile)

    @staticmethod
    def build_structured_response(profile: CitizenProfile) -> CitizenProfileResponse:
        user = profile.user
        preferred_language = user.profile.preferred_language if user.profile else "en"
        completion = calculate_profile_completion(profile)
        family_summary = build_family_list_response(profile.family_members)

        return CitizenProfileResponse(
            id=profile.id,
            user_id=profile.user_id,
            personal=PersonalInfoOutput(
                full_name=user.full_name,
                email=user.email,
                mobile_number=user.mobile_number,
                email_verified=user.is_verified,
                profile_verified=False,
                date_of_birth=profile.date_of_birth,
                age=calculate_age_from_dob(profile.date_of_birth),
                gender=profile.gender,
                marital_status=profile.marital_status,
                preferred_language=preferred_language,
            ),
            location=LocationInfoOutput(
                state=profile.state,
                district=profile.district,
                mandal=profile.mandal,
                village_or_city=profile.village_or_city,
                pincode=profile.pincode,
                residential_address=profile.residential_address,
            ),
            education=EducationInfoOutput(
                highest_qualification=profile.highest_qualification,
                current_education_status=profile.current_education_status,
                course_name=profile.course_name,
                institution_name=profile.institution_name,
                completion_year=profile.completion_year,
                currently_studying=profile.currently_studying,
            ),
            occupation=OccupationInfoOutput(
                occupation_category=profile.occupation_category,
                occupation=profile.occupation,
                employment_status=profile.employment_status,
                organization_name=profile.organization_name,
                monthly_income=profile.monthly_income,
            ),
            income=IncomeInfoOutput(
                currency="INR",
                annual_personal_income=profile.annual_personal_income,
                annual_family_income=profile.annual_family_income,
                income_source=profile.income_source,
                income_category=profile.income_category,
                income_disclosure_status=profile.income_disclosure_status,
            ),
            family=family_summary,
            completion=completion,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
        )
