import re

from app.agents.state import DiscoveryAgentState
from app.agents.tools.scheme_tools import verify_scheme_source

UNSUPPORTED_GUARANTEE_PATTERNS = [
    re.compile(r"(?i)\bguaranteed\s+(approval|eligibility|selection)\b"),
    re.compile(r"(?i)\b100%\s+eligible\b"),
    re.compile(r"(?i)\bautomatically\s+approved\b"),
]


def _sanitize_claims(text: str) -> tuple[str, bool]:
    modified = False
    cleaned = text
    for pattern in UNSUPPORTED_GUARANTEE_PATTERNS:
        if pattern.search(cleaned):
            cleaned = pattern.sub("potentially relevant (subject to official eligibility check)", cleaned)
            modified = True
    return cleaned, modified


def make_reflection_node():
    """Create Node 6: Reflection and Quality Check Agent."""

    def reflection_node(state: DiscoveryAgentState) -> dict:
        recommendations = list(state.get("recommendations") or [])
        attempts = int(state.get("retrieval_attempts") or 1)
        max_attempts = int(state.get("max_retrieval_attempts") or 2)
        notes: list[str] = []

        # If no schemes were found and we haven't broadened yet, trigger 1 bounded retry
        if not recommendations and attempts < max_attempts:
            stages = list(state.get("agent_stages") or [])
            stages.append(
                {
                    "stage": "reflection",
                    "title": "Broadening Scheme Search",
                    "status": "retrying",
                    "detail": "Initial filters yielded no candidates; retrying retrieval with broader criteria.",
                }
            )
            return {
                "reflection_passed": False,
                "broaden_search": True,
                "reflection_notes": ["Retried retrieval with broadened criteria."],
                "agent_stages": stages,
            }

        verified_recommendations: list[dict] = []
        for rec in recommendations:
            ver = verify_scheme_source(rec)
            if not ver.is_valid_official_source:
                notes.append(f"Removed '{rec.get('scheme_name')}' due to unverified official source URL.")
                continue

            sanitized_why, why_changed = _sanitize_claims(str(rec.get("why_recommended") or ""))
            if why_changed:
                notes.append(f"Removed unsupported eligibility guarantee phrasing from '{rec.get('scheme_name')}'.")
            rec["why_recommended"] = sanitized_why

            cleaned_facts = []
            for fact in rec.get("confirmed_facts") or []:
                clean_fact, changed = _sanitize_claims(str(fact))
                if changed:
                    notes.append(f"Normalized unsupported claim in '{rec.get('scheme_name')}'.")
                cleaned_facts.append(clean_fact)
            rec["confirmed_facts"] = cleaned_facts

            verified_recommendations.append(rec)

        if not verified_recommendations:
            notes.append(
                "Insufficient verified scheme records matched your current query. "
                "Try removing strict filters or check official portals like myscheme.gov.in."
            )

        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "reflection",
                "title": "Verified Grounding & Quality",
                "status": "completed",
                "detail": (
                    f"Verified {len(verified_recommendations)} recommendations against official sources."
                ),
            }
        )

        return {
            "recommendations": verified_recommendations,
            "reflection_passed": True,
            "reflection_notes": notes,
            "agent_stages": stages,
        }

    return reflection_node
