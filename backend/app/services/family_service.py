from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status

from app.models.citizen_profile import CitizenProfile
from app.models.family_detail import FamilyDetail
from app.models.user import User
from app.repositories.family_repository import FamilyRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.family import (
    FamilyListResponse,
    FamilyMemberCreateRequest,
    FamilyMemberResponse,
    FamilyMemberUpdateRequest,
    calculate_age_from_dob,
)


def build_family_list_response(members: list[FamilyDetail]) -> FamilyListResponse:
    """Build structured family summary without assuming automatic household membership."""
    member_outputs: list[FamilyMemberResponse] = []
    dependent_count = 0

    for member in members:
        computed_age = (
            calculate_age_from_dob(member.date_of_birth)
            if member.date_of_birth is not None
            else member.age
        )
        if member.dependency_status:
            dependent_count += 1
        member_outputs.append(
            FamilyMemberResponse(
                id=member.id,
                profile_id=member.profile_id,
                relationship=member.relationship,
                name=member.name,
                date_of_birth=member.date_of_birth,
                age=computed_age,
                occupation=member.occupation,
                income=member.income,
                dependency_status=member.dependency_status,
                created_at=member.created_at,
                updated_at=member.updated_at,
            )
        )

    if members and all(member.income is not None for member in members):
        declared_total: Decimal | None = sum(
            (member.income for member in members if member.income is not None),
            Decimal("0.00"),
        )
        note = (
            "Sum of declared family member incomes; household membership is not "
            "automatically assumed for scheme eligibility."
        )
    else:
        declared_total = None
        note = (
            "Aggregate family member income is calculated only when income is "
            "disclosed for all listed family members; household membership is not assumed."
        )

    return FamilyListResponse(
        members=member_outputs,
        member_count=len(member_outputs),
        dependent_count=dependent_count,
        declared_members_income_total=declared_total,
        income_calculation_note=note,
    )


class FamilyService:
    """Business logic for managing citizen family member records."""

    def __init__(
        self,
        profile_repo: ProfileRepository,
        family_repo: FamilyRepository,
    ) -> None:
        self.profile_repo = profile_repo
        self.family_repo = family_repo

    def _require_own_profile(self, user: User) -> CitizenProfile:
        profile = self.profile_repo.get_by_user_id(user.id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Please create your citizen profile before managing family members.",
            )
        return profile

    def list_family_members(self, user: User) -> FamilyListResponse:
        profile = self._require_own_profile(user)
        members = self.family_repo.list_by_profile_id(profile.id)
        return build_family_list_response(members)

    def add_family_member(
        self,
        user: User,
        payload: FamilyMemberCreateRequest,
    ) -> FamilyMemberResponse:
        profile = self._require_own_profile(user)
        member = FamilyDetail(
            profile_id=profile.id,
            relationship=payload.relationship.value,
            name=payload.name,
            date_of_birth=payload.date_of_birth,
            age=payload.age,
            occupation=payload.occupation,
            income=payload.income,
            dependency_status=payload.dependency_status,
        )
        created = self.family_repo.create(member)
        return self._to_response(created)

    def update_family_member(
        self,
        user: User,
        family_id: UUID,
        payload: FamilyMemberUpdateRequest,
    ) -> FamilyMemberResponse:
        profile = self._require_own_profile(user)
        member = self.family_repo.get_by_id_and_profile(family_id, profile.id)
        if not member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Family member record not found.",
            )

        fields_set = payload.model_fields_set
        if "relationship" in fields_set:
            if payload.relationship is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Relationship cannot be empty.",
                )
            member.relationship = payload.relationship.value
        if "name" in fields_set:
            if payload.name is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Family member name cannot be empty.",
                )
            member.name = payload.name
        if "date_of_birth" in fields_set:
            member.date_of_birth = payload.date_of_birth
            if payload.date_of_birth is not None:
                member.age = calculate_age_from_dob(payload.date_of_birth)
        if "age" in fields_set and ("date_of_birth" not in fields_set or payload.date_of_birth is None):
            member.age = payload.age
        if "occupation" in fields_set:
            member.occupation = payload.occupation
        if "income" in fields_set:
            member.income = payload.income
        if "dependency_status" in fields_set and payload.dependency_status is not None:
            member.dependency_status = payload.dependency_status

        updated = self.family_repo.save(member)
        return self._to_response(updated)

    def delete_family_member(self, user: User, family_id: UUID) -> None:
        profile = self._require_own_profile(user)
        member = self.family_repo.get_by_id_and_profile(family_id, profile.id)
        if not member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Family member record not found.",
            )
        self.family_repo.delete(member)

    @staticmethod
    def _to_response(member: FamilyDetail) -> FamilyMemberResponse:
        computed_age = (
            calculate_age_from_dob(member.date_of_birth)
            if member.date_of_birth is not None
            else member.age
        )
        return FamilyMemberResponse(
            id=member.id,
            profile_id=member.profile_id,
            relationship=member.relationship,
            name=member.name,
            date_of_birth=member.date_of_birth,
            age=computed_age,
            occupation=member.occupation,
            income=member.income,
            dependency_status=member.dependency_status,
            created_at=member.created_at,
            updated_at=member.updated_at,
        )
