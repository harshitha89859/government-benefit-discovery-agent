from uuid import UUID

from sqlalchemy.orm import Session

from app.agents.eligibility.state import EligibilityAgentState
from app.repositories.profile_repository import ProfileRepository
from app.repositories.user_repository import UserRepository
from app.services.profile_service import ProfileService


def make_profile_node(db: Session):
    """Node 1: Retrieve authenticated citizen's profile from Module 2."""

    def profile_node(state: EligibilityAgentState) -> dict:
        user_id = UUID(state["user_id"])
        service = ProfileService(ProfileRepository(db), UserRepository(db))
        structured = service.get_structured_profile_for_user(user_id)

        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "profile_retrieval",
                "title": "Retrieved Citizen Profile",
                "status": "completed",
                "detail": (
                    "Loaded authenticated citizen profile."
                    if structured is not None
                    else "Citizen profile has not been created yet."
                ),
            }
        )

        return {
            "has_citizen_profile": structured is not None,
            "structured_profile": structured,
            "agent_stages": stages,
        }

    return profile_node
