from uuid import UUID

from sqlalchemy.orm import Session

from app.agents.state import DiscoveryAgentState
from app.agents.tools.profile_tools import get_citizen_profile


def make_profile_retrieval_node(db: Session):
    """Create Node 1: Read-only authenticated Citizen Profile Retrieval Agent."""

    def profile_retrieval_node(state: DiscoveryAgentState) -> dict:
        user_id = UUID(state["user_id"])
        profile_result = get_citizen_profile(db, user_id)
        citizen_ctx = dict(profile_result.citizen_context or {})
        if "selected_occupation" in state:
            sel_occ = (state.get("selected_occupation") or "").strip().lower()
            citizen_ctx["occupation_category"] = sel_occ or None

        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "profile_retrieval",
                "title": "Profile Context Retrieved",
                "status": "completed",
                "detail": (
                    "Loaded citizen profile context (location, education, occupation, income)."
                    if profile_result.has_citizen_profile
                    else "No citizen profile saved yet; using search query and selected filters."
                ),
            }
        )

        return {
            "citizen_context": citizen_ctx,
            "has_citizen_profile": profile_result.has_citizen_profile,
            "missing_profile_fields": profile_result.missing_profile_fields,
            "agent_stages": stages,
        }

    return profile_retrieval_node
