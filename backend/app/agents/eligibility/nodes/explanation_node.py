from app.agents.eligibility.state import EligibilityAgentState
from app.agents.llm_client import LLMService
from app.services.eligibility_explanation_service import EligibilityExplanationService


def make_explanation_node(llm_service: LLMService | None = None):
    """Node 7: Generate simple-English explanation of the deterministic evaluation."""
    explainer = EligibilityExplanationService(llm_service=llm_service)

    def explanation_node(state: EligibilityAgentState) -> dict:
        scheme_name = (state.get("scheme_data") or {}).get("scheme_name", "Selected Scheme")
        overall = state.get("overall_result", "NEEDS_MANUAL_REVIEW")
        satisfied = list(state.get("satisfied_conditions") or [])
        unsatisfied = list(state.get("unsatisfied_conditions") or [])
        missing = list(state.get("missing_information") or [])
        manual_review = list(state.get("manual_review_conditions") or [])

        simple_explanation, recommendations = explainer.generate_explanation(
            scheme_name=scheme_name,
            overall_result=overall,
            satisfied=satisfied,
            unsatisfied=unsatisfied,
            missing_fields=missing,
            manual_review=manual_review,
        )

        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "explanation_generation",
                "title": "Generated Plain-English Report",
                "status": "completed",
                "detail": "Prepared simple-English summary and next-step recommendations.",
            }
        )

        return {
            "simple_explanation": simple_explanation,
            "recommendations": recommendations,
            "agent_stages": stages,
        }

    return explanation_node
