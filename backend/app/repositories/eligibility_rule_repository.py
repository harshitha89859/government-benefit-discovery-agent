from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.eligibility_rule import SchemeEligibilityRule


class EligibilityRuleRepository:
    """Database access layer for scheme_eligibility_rules."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_scheme(self, scheme_id: UUID) -> list[SchemeEligibilityRule]:
        stmt = (
            select(SchemeEligibilityRule)
            .where(SchemeEligibilityRule.scheme_id == scheme_id)
            .order_by(
                SchemeEligibilityRule.condition_group.asc(),
                SchemeEligibilityRule.created_at.asc(),
            )
        )
        return list(self.db.scalars(stmt).all())

    def get_by_id(self, rule_id: UUID) -> SchemeEligibilityRule | None:
        stmt = select(SchemeEligibilityRule).where(SchemeEligibilityRule.id == rule_id)
        return self.db.scalar(stmt)

    def create(self, rule: SchemeEligibilityRule) -> SchemeEligibilityRule:
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def save(self, rule: SchemeEligibilityRule) -> SchemeEligibilityRule:
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def delete(self, rule: SchemeEligibilityRule) -> None:
        self.db.delete(rule)
        self.db.commit()

    def mark_verified(self, rule: SchemeEligibilityRule) -> SchemeEligibilityRule:
        rule.verification_status = "verified"
        rule.last_verified_at = datetime.now(timezone.utc)
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        return rule
