from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.agents.eligibility.state import EligibilityAgentState
from app.repositories.eligibility_rule_repository import EligibilityRuleRepository
from app.repositories.scheme_repository import SchemeRepository


def make_scheme_node(db: Session):
    """Node 2: Retrieve selected scheme and its structured eligibility criteria."""

    def scheme_node(state: EligibilityAgentState) -> dict:
        scheme_id = UUID(state["scheme_id"])
        scheme = SchemeRepository(db).get_by_id(scheme_id)
        if not scheme or not scheme.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Government scheme not found.",
            )

        rules_orm = EligibilityRuleRepository(db).list_by_scheme(scheme_id)
        rules_list = [
            {
                "id": str(r.id),
                "criterion_name": r.criterion_name,
                "criterion_description": r.criterion_description,
                "criterion_category": r.criterion_category,
                "profile_field": r.profile_field,
                "operator": r.operator,
                "expected_value": r.expected_value,
                "is_mandatory": r.is_mandatory,
                "condition_group": r.condition_group,
                "logical_operator": r.logical_operator,
                "official_source_url": r.official_source_url,
                "verification_status": r.verification_status,
                "last_verified_at": r.last_verified_at.isoformat() if r.last_verified_at else None,
                "rule_version": r.rule_version,
            }
            for r in rules_orm
        ]

        source_urls = list(
            dict.fromkeys(
                [u for u in ([scheme.official_url, scheme.source_url] + [r["official_source_url"] for r in rules_list]) if u]
            )
        )
        verified_dates = [r.last_verified_at for r in rules_orm if r.last_verified_at is not None]
        if scheme.last_verified_at:
            verified_dates.append(scheme.last_verified_at)
        latest_verified = max(verified_dates).isoformat() if verified_dates else None

        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "scheme_retrieval",
                "title": "Loaded Scheme & Eligibility Rules",
                "status": "completed",
                "detail": f"Retrieved '{scheme.scheme_name}' with {len(rules_list)} rule(s).",
            }
        )

        return {
            "scheme_data": {
                "scheme_id": str(scheme.id),
                "scheme_name": scheme.scheme_name,
                "department": scheme.department,
                "official_url": scheme.official_url,
                "source_url": scheme.source_url,
                "verification_status": scheme.verification_status,
            },
            "rules": rules_list,
            "official_source_urls": source_urls,
            "rules_last_verified_at": latest_verified,
            "agent_stages": stages,
        }

    return scheme_node
