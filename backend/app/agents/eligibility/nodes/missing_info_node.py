from app.agents.eligibility.state import EligibilityAgentState


def make_missing_info_node():
    """Nodes 5 & 6: Consolidate missing citizen info and confirm deterministic overall result."""

    def missing_info_node(state: EligibilityAgentState) -> dict:
        missing = list(state.get("missing_information") or [])
        has_profile = bool(state.get("has_citizen_profile", False))

        if not has_profile and not missing:
            missing = [
                {
                    "profile_field": "citizen_profile",
                    "criterion_name": "Citizen Profile",
                    "prompt": "Complete your Citizen Profile so scheme rules can be evaluated.",
                }
            ]

        overall = state.get("overall_result", "NEEDS_MANUAL_REVIEW")
        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "missing_info_detection",
                "title": "Checked Missing Information & Overall Outcome",
                "status": "completed",
                "detail": f"Outcome: {overall} | Missing fields: {len(missing)}.",
            }
        )

        return {
            "missing_information": missing,
            "overall_result": overall,
            "agent_stages": stages,
        }

    return missing_info_node
