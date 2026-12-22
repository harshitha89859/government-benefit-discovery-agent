from app.agents.eligibility.state import EligibilityAgentState
from app.services.eligibility_engine import extract_mapped_profile_data


def make_mapping_node():
    """Node 3: Map Module 2 citizen profile into normalized rule-evaluation fields."""

    def mapping_node(state: EligibilityAgentState) -> dict:
        structured = state.get("structured_profile")
        mapped = extract_mapped_profile_data(structured)

        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "data_mapping",
                "title": "Mapped Citizen Profile Fields",
                "status": "completed",
                "detail": f"Prepared {sum(1 for v in mapped.values() if v is not None)} populated field(s) for rule evaluation.",
            }
        )

        return {
            "mapped_profile": mapped,
            "agent_stages": stages,
        }

    return mapping_node
