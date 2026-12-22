from fastapi import HTTPException, status

from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserBasicUpdateRequest


class UserService:
    """Business logic for retrieving and updating basic citizen account details."""

    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    def get_user_profile(self, user: User) -> User:
        return user

    def update_basic_info(self, user: User, payload: UserBasicUpdateRequest) -> User:
        if payload.mobile_number and payload.mobile_number != user.mobile_number:
            existing = self.user_repo.get_by_mobile(payload.mobile_number)
            if existing and existing.id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This mobile number is already associated with another account.",
                )

        return self.user_repo.update_user_basic(
            user,
            full_name=payload.full_name,
            mobile_number=payload.mobile_number,
            preferred_language=payload.preferred_language,
        )
