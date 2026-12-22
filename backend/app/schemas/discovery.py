from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DiscoverRequest(BaseModel):
    """Start scheme discovery using citizen profile and optional filters."""

    query: str | None = Field(default=None, max_length=1000)
    categories: list[str] = Field(default_factory=list)
    state: str | None = Field(default=None, max_length=100)
    occupation_category: str | None = Field(default=None, max_length=64)
    top_k: int = Field(default=6, ge=1, le=15)


class DiscoverSearchRequest(BaseModel):
    """Natural-language scheme search request."""

    query: str = Field(..., min_length=3, max_length=1000)
    categories: list[str] = Field(default_factory=list)
    state: str | None = Field(default=None, max_length=100)
    occupation_category: str | None = Field(default=None, max_length=64)
    top_k: int = Field(default=6, ge=1, le=15)


class RankingSignals(BaseModel):
    location_relevance: float
    occupation_relevance: float
    education_relevance: float
    interest_match: float
    semantic_similarity: float
    source_reliability: float
    overall_score: float


class SchemeRecommendationOutput(BaseModel):
    """Explainable, source-grounded scheme recommendation for citizen exploration."""

    scheme_id: UUID
    scheme_name: str
    department: str
    scheme_level: str
    applicable_state: str | None
    category: str
    benefits: str
    eligibility_summary: str
    why_recommended: str
    confirmed_facts: list[str]
    verification_notes: list[str]
    missing_profile_fields: list[str]
    official_url: str
    source_url: str
    verification_status: str
    last_verified_at: datetime | None = None
    ranking_signals: RankingSignals
    retrieved_evidence_count: int


class DiscoverySessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_id: UUID
    status: str
    query_text: str | None
    selected_categories: list[str]
    selected_state: str | None
    has_citizen_profile: bool
    missing_profile_fields: list[str]
    intent_summary: dict[str, Any]
    recommendations: list[SchemeRecommendationOutput]
    agent_stages: list[dict[str, Any]]
    disclaimer: str
    created_at: datetime
