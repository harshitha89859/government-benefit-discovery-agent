from typing import Any, TypedDict


class DiscoveryAgentState(TypedDict, total=False):
    """LangGraph shared state passed across the 6 discovery workflow nodes."""

    user_id: str
    query_text: str | None
    selected_categories: list[str]
    selected_state: str | None
    selected_occupation: str | None
    top_k: int

    # Node 1 output (anonymized, read-only citizen profile context)
    citizen_context: dict[str, Any]
    has_citizen_profile: bool
    missing_profile_fields: list[str]

    # Node 2 output
    intent_summary: dict[str, Any]
    search_query: str

    # Node 3 output
    candidate_schemes: list[dict[str, Any]]
    retrieved_chunks: list[dict[str, Any]]
    broaden_search: bool

    # Node 4 output
    ranked_schemes: list[dict[str, Any]]

    # Node 5 output
    recommendations: list[dict[str, Any]]

    # Node 6 output
    reflection_passed: bool
    reflection_notes: list[str]
    retrieval_attempts: int
    max_retrieval_attempts: int

    # Observability
    agent_stages: list[dict[str, Any]]
    error: str | None
