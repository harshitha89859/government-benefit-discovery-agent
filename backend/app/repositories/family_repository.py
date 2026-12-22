from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.family_detail import FamilyDetail


class FamilyRepository:
    """Database access layer for family_details scoped strictly to profile_id."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_profile_id(self, profile_id: UUID) -> list[FamilyDetail]:
        stmt = (
            select(FamilyDetail)
            .where(FamilyDetail.profile_id == profile_id)
            .order_by(FamilyDetail.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def get_by_id_and_profile(self, family_id: UUID, profile_id: UUID) -> FamilyDetail | None:
        stmt = select(FamilyDetail).where(
            FamilyDetail.id == family_id,
            FamilyDetail.profile_id == profile_id,
        )
        return self.db.scalar(stmt)

    def create(self, member: FamilyDetail) -> FamilyDetail:
        self.db.add(member)
        self.db.commit()
        self.db.refresh(member)
        return member

    def save(self, member: FamilyDetail) -> FamilyDetail:
        self.db.add(member)
        self.db.commit()
        self.db.refresh(member)
        return member

    def delete(self, member: FamilyDetail) -> None:
        self.db.delete(member)
        self.db.commit()
