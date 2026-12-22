from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.repositories.family_repository import FamilyRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.auth import MessageResponse
from app.schemas.family import (
    FamilyListResponse,
    FamilyMemberCreateRequest,
    FamilyMemberResponse,
    FamilyMemberUpdateRequest,
)
from app.services.family_service import FamilyService

router = APIRouter(prefix="/profiles/me/family", tags=["Citizen Family Details"])


def _get_family_service(db: Session = Depends(get_db)) -> FamilyService:
    return FamilyService(ProfileRepository(db), FamilyRepository(db))


@router.post(
    "",
    response_model=FamilyMemberResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a family member",
)
def add_family_member(
    payload: FamilyMemberCreateRequest,
    current_user: User = Depends(get_current_user),
    family_service: FamilyService = Depends(_get_family_service),
) -> FamilyMemberResponse:
    """Add a family member record to the authenticated citizen's profile."""
    return family_service.add_family_member(current_user, payload)


@router.get(
    "",
    response_model=FamilyListResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve all family members",
)
def list_family_members(
    current_user: User = Depends(get_current_user),
    family_service: FamilyService = Depends(_get_family_service),
) -> FamilyListResponse:
    """Return all family members associated with the authenticated citizen's profile."""
    return family_service.list_family_members(current_user)


@router.put(
    "/{family_id}",
    response_model=FamilyMemberResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a family member",
)
def update_family_member(
    family_id: UUID,
    payload: FamilyMemberUpdateRequest,
    current_user: User = Depends(get_current_user),
    family_service: FamilyService = Depends(_get_family_service),
) -> FamilyMemberResponse:
    """Update a family member belonging strictly to the authenticated citizen."""
    return family_service.update_family_member(current_user, family_id, payload)


@router.delete(
    "/{family_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a family member",
)
def delete_family_member(
    family_id: UUID,
    current_user: User = Depends(get_current_user),
    family_service: FamilyService = Depends(_get_family_service),
) -> MessageResponse:
    """Delete a family member belonging strictly to the authenticated citizen."""
    family_service.delete_family_member(current_user, family_id)
    return MessageResponse(message="Family member removed successfully.")
