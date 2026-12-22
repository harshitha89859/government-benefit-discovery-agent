from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserBasicUpdateRequest, UserResponse
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


def _get_user_service(db: Session = Depends(get_db)) -> UserService:
    return UserService(UserRepository(db))


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve current user basic profile",
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    user_service: UserService = Depends(_get_user_service),
) -> UserResponse:
    """Return authenticated user details and extensible profile placeholder."""
    user = user_service.get_user_profile(current_user)
    return UserResponse.model_validate(user)


@router.put(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Update current user basic account details",
)
def update_my_profile(
    payload: UserBasicUpdateRequest,
    current_user: User = Depends(get_current_user),
    user_service: UserService = Depends(_get_user_service),
) -> UserResponse:
    """Update basic account fields (full name, mobile number, preferred language)."""
    updated_user = user_service.update_basic_info(current_user, payload)
    return UserResponse.model_validate(updated_user)
