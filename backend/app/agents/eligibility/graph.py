from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agents.eligibility.nodes.evaluation_node import make_evaluation_node
from app.agents.eligibility.nodes.explanation_node import make_explanation_node
from app.agents.eligibility.nodes.mapping_node import make_mapping_node
from app.agents.eligibility.nodes.missing_info_node import make_missing_info_node
from app.agents.eligibility.nodes.profile_node import make_profile_node
from app.agents.eligibility.nodes.scheme_node import make_scheme_node
from app.agents.eligibility.nodes.validation_node import make_validation_node
from app.agents.eligibility.state import EligibilityAgentState
from app.agents.llm_client import LLMService
from app.core.config import get_settings


def build_eligibility_graph(
    *,
    db: Session,
    llm_service: LLMService | None = None,
):
    """Compile the LangGraph StateGraph for Module 4 Eligibility Analysis."""
    graph = StateGraph(EligibilityAgentState)

    graph.add_node("profile_retrieval", make_profile_node(db))
    graph.add_node("scheme_retrieval", make_scheme_node(db))
    graph.add_node("data_mapping", make_mapping_node())
    graph.add_node("rule_evaluation", make_evaluation_node())
    graph.add_node("missing_info_detection", make_missing_info_node())
    graph.add_node("explanation_generation", make_explanation_node(llm_service))
    graph.add_node("reflection_validation", make_validation_node())

    graph.add_edge(START, "profile_retrieval")
    graph.add_edge("profile_retrieval", "scheme_retrieval")
    graph.add_edge("scheme_retrieval", "data_mapping")
    graph.add_edge("data_mapping", "rule_evaluation")
    graph.add_edge("rule_evaluation", "missing_info_detection")
    graph.add_edge("missing_info_detection", "explanation_generation")
    graph.add_edge("explanation_generation", "reflection_validation")
    graph.add_edge("reflection_validation", END)

    return graph.compile()


def run_eligibility_workflow(
    *,
    db: Session,
    initial_state: EligibilityAgentState,
    llm_service: LLMService | None = None,
) -> EligibilityAgentState:
    """Execute the eligibility analysis LangGraph workflow with bounded recursion and timeout."""
    settings = get_settings()
    compiled_graph = build_eligibility_graph(db=db, llm_service=llm_service)
    config = {"recursion_limit": settings.AGENT_RECURSION_LIMIT}
    timeout_seconds = max(5, settings.AGENT_EXECUTION_TIMEOUT_SECONDS)

    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(compiled_graph.invoke, initial_state, config)
        try:
            return future.result(timeout=timeout_seconds)
        except FuturesTimeoutError as exc:
            raise TimeoutError(
                f"Eligibility analysis agent exceeded execution timeout ({timeout_seconds}s)."
            ) from exc
