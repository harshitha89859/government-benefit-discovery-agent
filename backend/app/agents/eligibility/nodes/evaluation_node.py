from dataclasses import asdict

from app.agents.eligibility.state import EligibilityAgentState
from app.services.eligibility_engine import EligibilityEngine


def make_evaluation_node():
    """Node 4: Execute deterministic rule-based eligibility evaluation."""

    def evaluation_node(state: EligibilityAgentState) -> dict:
        rules = list(state.get("rules") or [])
        mapped_profile = dict(state.get("mapped_profile") or {})
        has_profile = bool(state.get("has_citizen_profile", False))

        report = EligibilityEngine.evaluate_scheme(
            rules=rules,
            mapped_profile=mapped_profile,
            has_profile=has_profile,
        )

        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "rule_evaluation",
                "title": "Evaluated Scheme Eligibility Rules",
                "status": "completed",
                "detail": f"Evaluated {len(report.evaluations)} criterion/criteria deterministically.",
            }
        )

        return {
            "rule_evaluations": [asdict(ev) for ev in report.evaluations],
            "rule_version": report.rule_version,
            "overall_result": report.overall_result,
            "satisfied_conditions": report.satisfied_conditions,
            "unsatisfied_conditions": report.unsatisfied_conditions,
            "missing_information": report.missing_fields,
            "manual_review_conditions": report.manual_review_conditions,
            "agent_stages": stages,
        }

    return evaluation_node
