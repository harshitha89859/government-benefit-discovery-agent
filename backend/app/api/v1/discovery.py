from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.repositories.discovery_repository import DiscoveryRepository
from app.schemas.discovery import (
    DiscoverRequest,
    DiscoverSearchRequest,
    DiscoverySessionResponse,
)
from app.services.discovery_service import DiscoveryService

router = APIRouter(prefix="/agents", tags=["AI Scheme Discovery Agent"])


def _get_discovery_service(db: Session = Depends(get_db)) -> DiscoveryService:
    return DiscoveryService(db, DiscoveryRepository(db))


@router.post(
    "/discover",
    response_model=DiscoverySessionResponse,
    status_code=status.HTTP_200_OK,
    summary="Run AI scheme discovery agent for the authenticated citizen",
)
def discover_schemes(
    payload: DiscoverRequest,
    current_user: User = Depends(get_current_user),
    discovery_service: DiscoveryService = Depends(_get_discovery_service),
) -> DiscoverySessionResponse:
    """Discover and rank relevant government schemes using the LangGraph RAG workflow."""
    return discovery_service.run_discovery(
        user=current_user,
        query_text=payload.query,
        categories=payload.categories,
        state=payload.state,
        occupation_category=payload.occupation_category,
        top_k=payload.top_k,
    )


@router.post(
    "/discover/search",
    response_model=DiscoverySessionResponse,
    status_code=status.HTTP_200_OK,
    summary="Search schemes with a citizen natural-language query",
)
def search_schemes_with_agent(
    payload: DiscoverSearchRequest,
    current_user: User = Depends(get_current_user),
    discovery_service: DiscoveryService = Depends(_get_discovery_service),
) -> DiscoverySessionResponse:
    """Run natural-language scheme discovery grounded in verified official sources."""
    return discovery_service.run_discovery(
        user=current_user,
        query_text=payload.query,
        categories=payload.categories,
        state=payload.state,
        occupation_category=payload.occupation_category,
        top_k=payload.top_k,
    )


@router.get(
    "/discover/{session_id}",
    response_model=DiscoverySessionResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve saved discovery session results",
)
def get_discovery_session(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    discovery_service: DiscoveryService = Depends(_get_discovery_service),
) -> DiscoverySessionResponse:
    """Return a previously completed discovery session owned by the current citizen."""
    return discovery_service.get_session(user=current_user, session_id=session_id)
