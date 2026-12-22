from app.agents.state import DiscoveryAgentState
from app.agents.tools.scheme_tools import rank_schemes


def make_scheme_ranking_node():
    """Create Node 4: Transparent Explainable Scheme Ranking Agent."""

    def scheme_ranking_node(state: DiscoveryAgentState) -> dict:
        candidates = list(state.get("candidate_schemes") or [])
        citizen_context = state.get("citizen_context") or {}
        intent_summary = state.get("intent_summary") or {}
        retrieved_chunks = list(state.get("retrieved_chunks") or [])
        top_k = int(state.get("top_k") or 6)

        ranked = rank_schemes(
            schemes=candidates,
            citizen_context=citizen_context,
            intent_summary=intent_summary,
            retrieved_chunks=retrieved_chunks,
            top_k=top_k,
        )

        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "scheme_ranking",
                "title": "Ranked Schemes by Relevance",
                "status": "completed",
                "detail": f"Ranked top {len(ranked)} schemes using transparent location, occupation, education, interest, and RAG criteria.",
            }
        )

        return {
            "ranked_schemes": ranked,
            "agent_stages": stages,
        }

    return scheme_ranking_node
