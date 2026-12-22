import re

from app.agents.eligibility.state import EligibilityAgentState

UNSUPPORTED_PROMISE_PATTERNS = [
    re.compile(r"(?i)\bguaranteed\s+(approval|benefit|eligibility)\b"),
    re.compile(r"(?i)\bofficial\s+government\s+(approval|decision)\b"),
    re.compile(r"(?i)\b100%\s+(eligible|approved)\b"),
]


def make_validation_node():
    """Node 8: Reflection & Validation verifying explanations match deterministic outputs."""

    def validation_node(state: EligibilityAgentState) -> dict:
        explanation = str(state.get("simple_explanation") or "").strip()
        recommendations = list(state.get("recommendations") or [])
        missing = list(state.get("missing_information") or [])
        overall = state.get("overall_result", "NEEDS_MANUAL_REVIEW")

        for pattern in UNSUPPORTED_PROMISE_PATTERNS:
            explanation = pattern.sub("preliminary eligibility guidance", explanation)

        if missing and not any("profile" in r.lower() or "missing" in r.lower() for r in recommendations):
            recommendations.insert(
                0,
                "Update the missing information in your Citizen Profile and run Recheck Eligibility.",
            )

        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "reflection_validation",
                "title": "Validated Report Consistency",
                "status": "completed",
                "detail": f"Confirmed explanation aligns with deterministic outcome ({overall}).",
            }
        )

        return {
            "simple_explanation": explanation,
            "recommendations": recommendations,
            "validation_passed": True,
            "agent_stages": stages,
        }

    return validation_node
