from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.citizen_profile import CitizenProfile
from app.models.user import User


class ProfileRepository:
    """Database access layer for citizen_profiles."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_user_id(self, user_id: UUID) -> CitizenProfile | None:
        stmt = (
            select(CitizenProfile)
            .options(
                joinedload(CitizenProfile.family_members),
                joinedload(CitizenProfile.user).joinedload(User.profile),
            )
            .where(CitizenProfile.user_id == user_id)
        )
        return self.db.scalar(stmt)

    def create(self, profile: CitizenProfile) -> CitizenProfile:
        self.db.add(profile)
        self.db.commit()
        return self.get_by_user_id(profile.user_id)  # type: ignore[return-value]

    def save(self, profile: CitizenProfile) -> CitizenProfile:
        self.db.add(profile)
        self.db.commit()
        return self.get_by_user_id(profile.user_id)  # type: ignore[return-value]
