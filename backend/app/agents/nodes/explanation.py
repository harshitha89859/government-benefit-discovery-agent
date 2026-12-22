from app.agents.llm_client import LLMService
from app.agents.state import DiscoveryAgentState
from app.agents.tools.retrieval_tools import generate_scheme_explanation


def make_explanation_node(llm_service: LLMService | None = None):
    """Create Node 5: Grounded Scheme Explanation Agent."""
    service = llm_service or LLMService()

    def explanation_node(state: DiscoveryAgentState) -> dict:
        ranked = list(state.get("ranked_schemes") or [])
        chunks = list(state.get("retrieved_chunks") or [])
        citizen_context = state.get("citizen_context") or {}
        missing_fields = list(state.get("missing_profile_fields") or [])

        chunks_by_scheme: dict[str, list[dict]] = {}
        for chunk in chunks:
            sid = str(chunk.get("metadata", {}).get("scheme_id") or "")
            if sid:
                chunks_by_scheme.setdefault(sid, []).append(chunk)

        recommendations: list[dict] = []
        for scheme in ranked:
            sid = str(scheme["scheme_id"])
            evidence = chunks_by_scheme.get(sid, [])
            source_warnings = list((scheme.get("source_verification") or {}).get("warnings") or [])

            explanation = generate_scheme_explanation(
                scheme_dict=scheme,
                evidence_chunks=evidence,
                citizen_context=citizen_context,
                missing_profile_fields=missing_fields,
                source_warnings=source_warnings,
                llm_service=service,
            )

            recommendations.append(
                {
                    "scheme_id": sid,
                    "scheme_name": scheme["scheme_name"],
                    "department": scheme["department"],
                    "scheme_level": scheme["scheme_level"],
                    "applicable_state": scheme.get("applicable_state"),
                    "category": scheme["category"],
                    "benefits": scheme["benefits"],
                    "eligibility_summary": scheme["eligibility_summary"],
                    "why_recommended": explanation["why_recommended"],
                    "confirmed_facts": explanation["confirmed_facts"],
                    "verification_notes": explanation["verification_notes"],
                    "missing_profile_fields": missing_fields,
                    "official_url": scheme["official_url"],
                    "source_url": scheme["source_url"],
                    "verification_status": scheme["verification_status"],
                    "last_verified_at": scheme.get("last_verified_at"),
                    "ranking_signals": scheme["ranking_signals"],
                    "retrieved_evidence_count": len(evidence),
                }
            )

        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "explanation",
                "title": "Generated Grounded Summaries",
                "status": "completed",
                "detail": (
                    f"Prepared {len(recommendations)} source-grounded recommendations "
                    f"({'LLM-assisted' if service.is_configured() else 'deterministic grounded mode'})."
                ),
            }
        )

        return {
            "recommendations": recommendations,
            "agent_stages": stages,
        }

    return explanation_node
