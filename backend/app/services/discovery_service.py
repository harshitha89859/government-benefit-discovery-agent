import logging
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.agents.graph import run_discovery_workflow
from app.agents.llm_client import LLMService
from app.agents.state import DiscoveryAgentState
from app.core.config import get_settings
from app.models.user import User
from app.rag.vector_store import SchemeVectorStore
from app.repositories.discovery_repository import DiscoveryRepository
from app.schemas.discovery import (
    DiscoverySessionResponse,
    SchemeRecommendationOutput,
)

logger = logging.getLogger(__name__)

DISCOVERY_DISCLAIMER = (
    "These recommendations are generated for scheme discovery and exploration only. "
    "They do not constitute guaranteed government approval or a final eligibility decision. "
    "Detailed eligibility verification is handled in the Eligibility Checker and on official government portals."
)


class DiscoveryService:
    """Orchestrates LangGraph scheme discovery sessions and stores results."""

    def __init__(
        self,
        db: Session,
        discovery_repo: DiscoveryRepository,
        vector_store: SchemeVectorStore | None = None,
        llm_service: LLMService | None = None,
    ) -> None:
        self.db = db
        self.discovery_repo = discovery_repo
        self.vector_store = vector_store or SchemeVectorStore()
        self.llm_service = llm_service or LLMService()

    def run_discovery(
        self,
        *,
        user: User,
        query_text: str | None,
        categories: list[str],
        state: str | None,
        top_k: int,
        occupation_category: str | None = None,
    ) -> DiscoverySessionResponse:
        settings = get_settings()
        initial_state: DiscoveryAgentState = {
            "user_id": str(user.id),
            "query_text": query_text.strip() if query_text else None,
            "selected_categories": [c.strip() for c in categories if c and c.strip()],
            "selected_state": state.strip() if state and state.strip() else None,
            "top_k": top_k,
            "retrieval_attempts": 0,
            "max_retrieval_attempts": 2,
            "broaden_search": False,
            "agent_stages": [],
        }
        if occupation_category is not None:
            initial_state["selected_occupation"] = occupation_category.strip().lower()

        try:
            final_state = run_discovery_workflow(
                db=self.db,
                vector_store=self.vector_store,
                initial_state=initial_state,
                llm_service=self.llm_service,
            )
        except TimeoutError as exc:
            logger.warning("Discovery timeout for user_id=%s: %s", user.id, exc)
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="Scheme discovery timed out. Please try again with a more specific query.",
            ) from exc
        except Exception as exc:
            logger.exception("Discovery workflow failed for user_id=%s", user.id)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to complete scheme discovery right now. Please try again.",
            ) from exc

        recommendations = list(final_state.get("recommendations") or [])
        stages = list(final_state.get("agent_stages") or [])
        intent_summary = dict(final_state.get("intent_summary") or {})
        missing_fields = list(final_state.get("missing_profile_fields") or [])
        has_profile = bool(final_state.get("has_citizen_profile", False))

        # Store session safely (intent_summary & agent_trace contain zero PII)
        session_record = self.discovery_repo.create_session(
            user_id=user.id,
            query_text=initial_state["query_text"],
            selected_categories=initial_state["selected_categories"],
            selected_state=initial_state["selected_state"],
            intent_summary={
                **intent_summary,
                "has_citizen_profile": has_profile,
                "missing_profile_fields": missing_fields,
                "reflection_notes": final_state.get("reflection_notes") or [],
            },
            recommendations=recommendations,
            agent_trace=stages,
            status="completed",
        )

        return DiscoverySessionResponse(
            session_id=session_record.id,
            status=session_record.status,
            query_text=session_record.query_text,
            selected_categories=session_record.selected_categories or [],
            selected_state=session_record.selected_state,
            has_citizen_profile=has_profile,
            missing_profile_fields=missing_fields,
            intent_summary=session_record.intent_summary or {},
            recommendations=[
                SchemeRecommendationOutput.model_validate(rec)
                for rec in recommendations
            ],
            agent_stages=stages,
            disclaimer=DISCOVERY_DISCLAIMER,
            created_at=session_record.created_at,
        )

    def get_session(self, *, user: User, session_id: UUID) -> DiscoverySessionResponse:
        session_record = self.discovery_repo.get_session_by_id_and_user(
            session_id=session_id,
            user_id=user.id,
        )
        if not session_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Discovery session not found.",
            )

        intent = session_record.intent_summary or {}
        return DiscoverySessionResponse(
            session_id=session_record.id,
            status=session_record.status,
            query_text=session_record.query_text,
            selected_categories=session_record.selected_categories or [],
            selected_state=session_record.selected_state,
            has_citizen_profile=bool(intent.get("has_citizen_profile", False)),
            missing_profile_fields=list(intent.get("missing_profile_fields") or []),
            intent_summary=intent,
            recommendations=[
                SchemeRecommendationOutput.model_validate(rec)
                for rec in (session_record.recommendations or [])
            ],
            agent_stages=session_record.agent_trace or [],
            disclaimer=DISCOVERY_DISCLAIMER,
            created_at=session_record.created_at,
        )
