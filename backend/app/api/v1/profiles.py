from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.repositories.profile_repository import ProfileRepository
from app.repositories.user_repository import UserRepository
from app.schemas.profile import (
    CitizenProfileCreateRequest,
    CitizenProfilePatchRequest,
    CitizenProfileResponse,
    ProfileCompletionResponse,
)
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/profiles", tags=["Citizen Profiles"])


def _get_profile_service(db: Session = Depends(get_db)) -> ProfileService:
    return ProfileService(ProfileRepository(db), UserRepository(db))


@router.post(
    "/",
    response_model=CitizenProfileResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create citizen profile",
)
def create_citizen_profile(
    payload: CitizenProfileCreateRequest,
    current_user: User = Depends(get_current_user),
    profile_service: ProfileService = Depends(_get_profile_service),
) -> CitizenProfileResponse:
    """Create the authenticated citizen's profile (one per user)."""
    return profile_service.create_profile(current_user, payload)


@router.get(
    "/me",
    response_model=CitizenProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve authenticated citizen profile",
)
def get_my_citizen_profile(
    current_user: User = Depends(get_current_user),
    profile_service: ProfileService = Depends(_get_profile_service),
) -> CitizenProfileResponse:
    """Return structured profile data for the authenticated citizen."""
    return profile_service.get_my_profile(current_user)


@router.put(
    "/me",
    response_model=CitizenProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update citizen profile (full replacement)",
)
def update_my_citizen_profile(
    payload: CitizenProfileCreateRequest,
    current_user: User = Depends(get_current_user),
    profile_service: ProfileService = Depends(_get_profile_service),
) -> CitizenProfileResponse:
    """Update all citizen profile sections."""
    return profile_service.update_profile_full(current_user, payload)


@router.patch(
    "/me",
    response_model=CitizenProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Partially update citizen profile",
)
def patch_my_citizen_profile(
    payload: CitizenProfilePatchRequest,
    current_user: User = Depends(get_current_user),
    profile_service: ProfileService = Depends(_get_profile_service),
) -> CitizenProfileResponse:
    """Update one or more fields on the authenticated citizen's profile."""
    return profile_service.update_profile_partial(current_user, payload)


@router.get(
    "/me/completion",
    response_model=ProfileCompletionResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve profile completion metrics",
)
def get_my_profile_completion(
    current_user: User = Depends(get_current_user),
    profile_service: ProfileService = Depends(_get_profile_service),
) -> ProfileCompletionResponse:
    """Return section-by-section completion status and percentage."""
    return profile_service.get_completion_status(current_user)
