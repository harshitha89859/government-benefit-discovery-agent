import json
import logging
import re

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm_client import LLMConfigurationError, LLMService
from app.agents.prompts.intent_prompt import INTENT_SYSTEM_PROMPT
from app.agents.state import DiscoveryAgentState
from app.schemas.profile import INDIAN_STATES_AND_UTS

logger = logging.getLogger(__name__)

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Education": ["education", "student", "scholarship", "college", "university", "undergraduate", "postgraduate", "school", "diploma", "study", "tuition", "epass", "nsp"],
    "Agriculture": ["agriculture", "farmer", "farming", "crop", "kisan", "rythu", "irrigation", "seed", "land", "kcc"],
    "Employment": ["employment", "job", "skill", "training", "artisan", "craft", "vishwakarma", "wage", "apprentice", "unemployed"],
    "Women and Child Welfare": ["women", "woman", "girl", "child", "maternity", "sukanya", "beti", "widow"],
    "Housing": ["housing", "house", "home", "awas", "pmay", "shelter"],
    "Healthcare": ["health", "healthcare", "hospital", "medical", "insurance", "ayushman", "pmjay", "treatment"],
    "Entrepreneurship": ["business", "entrepreneur", "startup", "loan", "mudra", "msme", "enterprise", "self employed", "self-employed"],
    "Social Welfare": ["pension", "aasara", "senior", "elderly", "disability", "social welfare", "vulnerable"],
    "Financial Assistance": ["financial", "pension", "savings", "apy", "atal", "subsidy", "grant", "income support"],
}

BENEFIT_KEYWORDS = [
    "scholarship",
    "loan",
    "pension",
    "insurance",
    "subsidy",
    "grant",
    "training",
    "housing",
    "assistance",
]


def _deterministic_intent(
    *,
    query_text: str | None,
    selected_categories: list[str],
    selected_state: str | None,
    citizen_context: dict,
) -> dict:
    q_lower = (query_text or "").lower()
    detected: list[str] = []

    for cat, keywords in CATEGORY_KEYWORDS.items():
        if any(re.search(rf"\b{re.escape(kw)}\b", q_lower) for kw in keywords):
            detected.append(cat)

    # Infer state from query if not explicitly selected
    target_state = selected_state or citizen_context.get("state")
    if not selected_state and q_lower:
        for canonical_lower, canonical_name in INDIAN_STATES_AND_UTS.items():
            if re.search(rf"\b{re.escape(canonical_lower)}\b", q_lower):
                target_state = canonical_name
                break

    # Infer helpful categories from citizen profile when query doesn't narrow to specific category
    occ_cat = str(citizen_context.get("occupation_category") or "").lower()
    is_studying = bool(citizen_context.get("currently_studying"))
    if not detected and not selected_categories:
        if occ_cat == "farmer":
            detected.append("Agriculture")
        elif occ_cat == "student" or is_studying:
            detected.append("Education")
        elif occ_cat in {"business_owner", "self_employed"}:
            detected.extend(["Entrepreneurship", "Financial Assistance"])
        elif occ_cat in {"daily_wage_worker", "unemployed"}:
            detected.extend(["Employment", "Social Welfare", "Financial Assistance"])

    for cat in selected_categories:
        if cat not in detected:
            detected.append(cat)

    benefit_types = [kw for kw in BENEFIT_KEYWORDS if kw in q_lower]

    query_parts = []
    if query_text and query_text.strip():
        query_parts.append(query_text.strip())
    if target_state:
        query_parts.append(target_state)
    if detected:
        query_parts.append(" ".join(detected))
    if occ_cat and occ_cat.replace("_", " ") not in (query_text or "").lower():
        query_parts.append(occ_cat.replace("_", " "))
    if is_studying and "student" not in (query_text or "").lower():
        query_parts.append("student scholarship")

    search_query = " ".join(part for part in query_parts if part).strip() or "government welfare schemes"

    return {
        "detected_categories": detected,
        "selected_categories": selected_categories,
        "target_state": target_state,
        "benefit_types": benefit_types,
        "search_query": search_query,
    }


def make_intent_understanding_node(llm_service: LLMService | None = None):
    """Create Node 2: Intent Understanding Agent."""
    service = llm_service or LLMService()

    def intent_understanding_node(state: DiscoveryAgentState) -> dict:
        query_text = state.get("query_text")
        selected_categories = list(state.get("selected_categories") or [])
        selected_state = state.get("selected_state")
        citizen_context = state.get("citizen_context") or {}

        intent = _deterministic_intent(
            query_text=query_text,
            selected_categories=selected_categories,
            selected_state=selected_state,
            citizen_context=citizen_context,
        )

        # Enhance intent with LLM when configured and user supplied a natural-language query
        if query_text and service.is_configured():
            try:
                user_msg = (
                    f"Citizen Query: {query_text}\n"
                    f"Explicitly Selected Categories: {selected_categories}\n"
                    f"Profile State: {citizen_context.get('state')}\n"
                    f"Profile Occupation Category: {citizen_context.get('occupation_category')}\n"
                    f"Currently Studying: {citizen_context.get('currently_studying')}"
                )
                raw = service.invoke_with_retry(
                    [
                        SystemMessage(content=INTENT_SYSTEM_PROMPT),
                        HumanMessage(content=user_msg),
                    ]
                )
                cleaned = raw.strip()
                if cleaned.startswith("```"):
                    cleaned = "\n".join(
                        line for line in cleaned.splitlines() if not line.strip().startswith("```")
                    ).strip()
                parsed = json.loads(cleaned)
                if isinstance(parsed, dict):
                    llm_cats = [str(c) for c in (parsed.get("detected_categories") or []) if c]
                    for cat in llm_cats:
                        if cat not in intent["detected_categories"]:
                            intent["detected_categories"].append(cat)
                    if not selected_state and parsed.get("target_state"):
                        intent["target_state"] = str(parsed["target_state"])
                    if parsed.get("benefit_types"):
                        intent["benefit_types"] = list(
                            dict.fromkeys(intent["benefit_types"] + [str(b) for b in parsed["benefit_types"]])
                        )
                    if parsed.get("search_query"):
                        intent["search_query"] = str(parsed["search_query"])
            except (LLMConfigurationError, Exception) as exc:
                logger.info("Using deterministic intent extraction (%s)", exc)

        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "intent_understanding",
                "title": "Search Intent Analyzed",
                "status": "completed",
                "detail": (
                    f"Categories: {', '.join(intent['detected_categories']) or 'All'} | "
                    f"State Focus: {intent['target_state'] or 'All India'}"
                ),
            }
        )

        return {
            "intent_summary": intent,
            "search_query": intent["search_query"],
            "agent_stages": stages,
        }

    return intent_understanding_node
