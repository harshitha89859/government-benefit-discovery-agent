from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agents.llm_client import LLMService
from app.agents.nodes.explanation import make_explanation_node
from app.agents.nodes.intent_understanding import make_intent_understanding_node
from app.agents.nodes.profile_retrieval import make_profile_retrieval_node
from app.agents.nodes.reflection import make_reflection_node
from app.agents.nodes.scheme_ranking import make_scheme_ranking_node
from app.agents.nodes.scheme_retrieval import make_scheme_retrieval_node
from app.agents.state import DiscoveryAgentState
from app.core.config import get_settings
from app.rag.vector_store import SchemeVectorStore


def _reflection_router(state: DiscoveryAgentState) -> str:
    """Conditional edge routing back to retrieval once if reflection requests broadening."""
    if not state.get("reflection_passed", True):
        return "retry_retrieval"
    return "done"


def build_discovery_graph(
    *,
    db: Session,
    vector_store: SchemeVectorStore,
    llm_service: LLMService | None = None,
):
    """Compile the 6-node LangGraph StateGraph for Scheme Discovery."""
    graph = StateGraph(DiscoveryAgentState)

    graph.add_node("profile_retrieval", make_profile_retrieval_node(db))
    graph.add_node("intent_understanding", make_intent_understanding_node(llm_service))
    graph.add_node("scheme_retrieval", make_scheme_retrieval_node(db, vector_store))
    graph.add_node("scheme_ranking", make_scheme_ranking_node())
    graph.add_node("explanation", make_explanation_node(llm_service))
    graph.add_node("reflection", make_reflection_node())

    graph.add_edge(START, "profile_retrieval")
    graph.add_edge("profile_retrieval", "intent_understanding")
    graph.add_edge("intent_understanding", "scheme_retrieval")
    graph.add_edge("scheme_retrieval", "scheme_ranking")
    graph.add_edge("scheme_ranking", "explanation")
    graph.add_edge("explanation", "reflection")

    graph.add_conditional_edges(
        "reflection",
        _reflection_router,
        {
            "retry_retrieval": "scheme_retrieval",
            "done": END,
        },
    )

    return graph.compile()


def run_discovery_workflow(
    *,
    db: Session,
    vector_store: SchemeVectorStore,
    initial_state: DiscoveryAgentState,
    llm_service: LLMService | None = None,
) -> DiscoveryAgentState:
    """Execute the compiled LangGraph workflow with bounded recursion and timeout."""
    settings = get_settings()
    compiled_graph = build_discovery_graph(
        db=db,
        vector_store=vector_store,
        llm_service=llm_service,
    )

    config = {"recursion_limit": settings.AGENT_RECURSION_LIMIT}
    timeout_seconds = max(5, settings.AGENT_EXECUTION_TIMEOUT_SECONDS)

    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(compiled_graph.invoke, initial_state, config)
        try:
            return future.result(timeout=timeout_seconds)
        except FuturesTimeoutError as exc:
            raise TimeoutError(
                f"Scheme discovery agent exceeded execution timeout ({timeout_seconds}s)."
            ) from exc
