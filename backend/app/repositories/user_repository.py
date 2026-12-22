from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.models.user import PasswordResetToken, User, UserProfile


class UserRepository:
    """Database access layer for user accounts, profiles, and reset tokens."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: UUID) -> User | None:
        stmt = (
            select(User)
            .options(joinedload(User.profile))
            .where(User.id == user_id)
        )
        return self.db.scalar(stmt)

    def get_by_email(self, email: str) -> User | None:
        stmt = (
            select(User)
            .options(joinedload(User.profile))
            .where(User.email == email.lower())
        )
        return self.db.scalar(stmt)

    def get_by_mobile(self, mobile_number: str) -> User | None:
        stmt = (
            select(User)
            .options(joinedload(User.profile))
            .where(User.mobile_number == mobile_number)
        )
        return self.db.scalar(stmt)

    def create_user_with_profile(
        self,
        *,
        full_name: str,
        email: str,
        mobile_number: str,
        hashed_password: str,
        role: str = "user",
    ) -> User:
        user = User(
            full_name=full_name,
            email=email.lower(),
            mobile_number=mobile_number,
            hashed_password=hashed_password,
            role=role,
            is_active=True,
            is_verified=False,
        )
        profile = UserProfile(
            user=user,
            preferred_language="en",
            profile_completion_percentage=20,
        )
        self.db.add(user)
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(user)
        return self.get_by_id(user.id)  # type: ignore[return-value]

    def update_user_basic(
        self,
        user: User,
        *,
        full_name: str | None = None,
        mobile_number: str | None = None,
        preferred_language: str | None = None,
    ) -> User:
        if full_name is not None:
            user.full_name = full_name
        if mobile_number is not None:
            user.mobile_number = mobile_number
        if preferred_language is not None:
            if user.profile is None:
                user.profile = UserProfile(
                    user_id=user.id,
                    preferred_language=preferred_language,
                    profile_completion_percentage=20,
                )
            else:
                user.profile.preferred_language = preferred_language

        self.db.commit()
        return self.get_by_id(user.id)  # type: ignore[return-value]

    def update_password(self, user: User, hashed_password: str) -> User:
        user.hashed_password = hashed_password
        self.db.add(user)
        self.db.flush()
        return user

    def invalidate_active_reset_tokens(self, user_id: UUID) -> None:
        now = datetime.now(timezone.utc)
        stmt = (
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.used_at.is_(None),
            )
            .values(used_at=now)
        )
        self.db.execute(stmt)

    def create_password_reset_token(
        self,
        *,
        user_id: UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> PasswordResetToken:
        self.invalidate_active_reset_tokens(user_id)
        reset_token = PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self.db.add(reset_token)
        self.db.commit()
        self.db.refresh(reset_token)
        return reset_token

    def get_reset_token_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        stmt = select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
        return self.db.scalar(stmt)

    def complete_password_reset(
        self,
        *,
        user: User,
        reset_token: PasswordResetToken,
        hashed_password: str,
    ) -> None:
        now = datetime.now(timezone.utc)
        user.hashed_password = hashed_password
        reset_token.used_at = now
        self.db.add(user)
        self.db.add(reset_token)
        # Invalidate any remaining unused tokens for this user within the same transaction
        stmt = (
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user.id,
                PasswordResetToken.id != reset_token.id,
                PasswordResetToken.used_at.is_(None),
            )
            .values(used_at=now)
        )
        self.db.execute(stmt)
        self.db.commit()
