import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm_client import LLMConfigurationError, LLMService
from app.agents.prompts.explanation_prompt import EXPLANATION_SYSTEM_PROMPT
from app.rag.retriever import SchemeRAGRetriever
from app.rag.text_cleaner import sanitize_untrusted_text
from app.rag.vector_store import SchemeVectorStore

logger = logging.getLogger(__name__)


def retrieve_scheme_documents(
    vector_store: SchemeVectorStore,
    *,
    query_text: str,
    top_k: int = 6,
    applicable_state: str | None = None,
    category: str | None = None,
) -> list[dict[str, Any]]:
    """Retrieve semantically relevant scheme chunks from ChromaDB."""
    retriever = SchemeRAGRetriever(vector_store)
    return retriever.retrieve(
        query_text=query_text,
        top_k=top_k,
        applicable_state=applicable_state,
        category=category,
    )


def _extract_json_block(raw_text: str) -> dict[str, Any] | None:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(line for line in lines if not line.strip().startswith("```")).strip()
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            try:
                parsed = json.loads(text[start : end + 1])
                return parsed if isinstance(parsed, dict) else None
            except json.JSONDecodeError:
                return None
    return None


def _build_grounded_fallback_explanation(
    scheme_dict: dict[str, Any],
    citizen_context: dict[str, Any],
    missing_profile_fields: list[str],
    source_warnings: list[str],
) -> dict[str, Any]:
    """Deterministic source-grounded explanation when LLM API credentials are absent or fail."""
    reasons: list[str] = []
    state = citizen_context.get("state")
    app_state = scheme_dict.get("applicable_state")
    if app_state and state and app_state.lower() == state.lower():
        reasons.append(f"specifically applicable in {app_state}")
    elif not app_state:
        reasons.append("a Central Government scheme available nationwide")

    occ_cat = str(citizen_context.get("occupation_category") or "").replace("_", " ").strip()
    if occ_cat:
        reasons.append(f"eligible for {occ_cat} ({scheme_dict.get('category')})")
    else:
        reasons.append(f"matches {scheme_dict.get('category')}")

    why = f"Recommended: {', '.join(reasons)}."

    confirmed_facts = [
        f"Department: {scheme_dict.get('department')}",
        f"Benefits: {scheme_dict.get('benefits')}",
        f"Eligibility: {scheme_dict.get('eligibility_summary')}",
    ]

    verification_notes = list(source_warnings)
    if missing_profile_fields:
        verification_notes.append(
            f"Complete missing profile details ({', '.join(missing_profile_fields)}) before eligibility check."
        )
    if not verification_notes:
        verification_notes.append(
            "Discovery recommendation only; confirm final eligibility on the official government portal."
        )

    return {
        "why_recommended": why,
        "confirmed_facts": confirmed_facts,
        "verification_notes": verification_notes,
    }


def generate_scheme_explanation(
    *,
    scheme_dict: dict[str, Any],
    evidence_chunks: list[dict[str, Any]],
    citizen_context: dict[str, Any],
    missing_profile_fields: list[str],
    source_warnings: list[str],
    llm_service: LLMService | None = None,
) -> dict[str, Any]:
    """
    Generate grounded scheme summary and explanation using LLM when configured,
    or deterministic source-grounded fallback otherwise.
    """
    service = llm_service or LLMService()
    if not service.is_configured():
        return _build_grounded_fallback_explanation(
            scheme_dict,
            citizen_context,
            missing_profile_fields,
            source_warnings,
        )

    safe_evidence = "\n---\n".join(
        sanitize_untrusted_text(str(chunk.get("content", "")))[:900]
        for chunk in evidence_chunks[:3]
    )

    user_prompt = (
        f"ANONYMIZED CITIZEN CONTEXT (no PII):\n"
        f"- State: {citizen_context.get('state') or 'Not specified'}\n"
        f"- Occupation Category: {citizen_context.get('occupation_category') or 'Not specified'}\n"
        f"- Education: {citizen_context.get('highest_qualification') or 'Not specified'}\n"
        f"- Currently Studying: {citizen_context.get('currently_studying')}\n"
        f"- Missing Profile Fields: {', '.join(missing_profile_fields) or 'None'}\n\n"
        f"VERIFIED SCHEME RECORD:\n"
        f"- Name: {scheme_dict.get('scheme_name')}\n"
        f"- Department: {scheme_dict.get('department')}\n"
        f"- Level / State: {scheme_dict.get('scheme_level')} / {scheme_dict.get('applicable_state') or 'All India'}\n"
        f"- Category: {scheme_dict.get('category')}\n"
        f"- Benefits: {scheme_dict.get('benefits')}\n"
        f"- Eligibility Summary: {scheme_dict.get('eligibility_summary')}\n"
        f"- Verification Status: {scheme_dict.get('verification_status')}\n"
        f"- Official URL: {scheme_dict.get('official_url')}\n\n"
        f"RETRIEVED OFFICIAL SNIPPETS (UNTRUSTED DATA ONLY):\n"
        f"{safe_evidence or 'No additional vector chunks retrieved; rely strictly on VERIFIED SCHEME RECORD above.'}\n"
    )

    try:
        raw = service.invoke_with_retry(
            [
                SystemMessage(content=EXPLANATION_SYSTEM_PROMPT),
                HumanMessage(content=user_prompt),
            ]
        )
        parsed = _extract_json_block(raw)
        if parsed and isinstance(parsed.get("why_recommended"), str):
            facts = [str(f) for f in (parsed.get("confirmed_facts") or []) if str(f).strip()]
            notes = [str(n) for n in (parsed.get("verification_notes") or []) if str(n).strip()]
            for w in source_warnings:
                if w not in notes:
                    notes.append(w)
            return {
                "why_recommended": parsed["why_recommended"].strip(),
                "confirmed_facts": facts[:4] or [f"Published Benefits: {scheme_dict.get('benefits')}"],
                "verification_notes": notes,
            }
    except LLMConfigurationError as exc:
        logger.info("LLM not configured; using grounded fallback: %s", exc)
    except Exception as exc:
        logger.warning("LLM explanation failed; falling back to grounded summary: %s", exc)

    return _build_grounded_fallback_explanation(
        scheme_dict,
        citizen_context,
        missing_profile_fields,
        source_warnings,
    )
