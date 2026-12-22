from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.scheme import Scheme
from app.rag.document_loader import is_approved_source_url
from app.repositories.scheme_repository import SchemeRepository


class SchemeSearchInput(BaseModel):
    query: str | None = None
    state: str | None = None
    categories: list[str] = Field(default_factory=list)
    limit: int = 25


class SourceVerificationOutput(BaseModel):
    is_valid_official_source: bool
    verification_status: str
    warnings: list[str]


def _scheme_to_dict(scheme: Scheme) -> dict[str, Any]:
    return {
        "scheme_id": str(scheme.id),
        "scheme_code": scheme.scheme_code,
        "scheme_name": scheme.scheme_name,
        "description": scheme.description,
        "department": scheme.department,
        "scheme_level": scheme.scheme_level,
        "applicable_state": scheme.applicable_state,
        "category": scheme.category,
        "target_beneficiaries": scheme.target_beneficiaries,
        "benefits": scheme.benefits,
        "eligibility_summary": scheme.eligibility_summary,
        "income_conditions": scheme.income_conditions,
        "age_conditions": scheme.age_conditions,
        "education_conditions": scheme.education_conditions,
        "occupation_conditions": scheme.occupation_conditions,
        "application_procedure": scheme.application_procedure,
        "official_url": scheme.official_url,
        "source_url": scheme.source_url,
        "verification_status": scheme.verification_status,
        "last_verified_at": scheme.last_verified_at.isoformat() if scheme.last_verified_at else None,
    }


def search_schemes(
    db: Session,
    *,
    query: str | None = None,
    state: str | None = None,
    categories: list[str] | None = None,
    limit: int = 30,
) -> list[dict[str, Any]]:
    """Search active schemes in PostgreSQL with optional keyword, state, and category hints."""
    repo = SchemeRepository(db)
    # Fetch active schemes within location scope first so multi-category scoring can run cleanly
    items, _ = repo.list_schemes(
        state=state,
        active_only=True,
        limit=max(limit, 50),
        offset=0,
    )
    results = [_scheme_to_dict(s) for s in items]

    if categories:
        cat_filtered = filter_by_category(results, categories)
        if cat_filtered:
            results = cat_filtered

    if query and not results:
        q_items, _ = repo.list_schemes(search=query, active_only=True, limit=limit)
        results = [_scheme_to_dict(s) for s in q_items]

    return results[:limit]


def filter_by_location(
    schemes: list[dict[str, Any]],
    state: str | None,
) -> list[dict[str, Any]]:
    """Keep central (all-India) schemes and schemes applicable to the citizen's state."""
    if not state:
        return schemes
    target = state.strip().lower()
    return [
        s
        for s in schemes
        if s.get("applicable_state") is None
        or str(s.get("applicable_state", "")).strip().lower() in {"", "all india", target}
    ]


def filter_by_category(
    schemes: list[dict[str, Any]],
    categories: list[str],
) -> list[dict[str, Any]]:
    """Keep schemes matching any of the requested categories (case-insensitive)."""
    if not categories:
        return schemes
    allowed = {c.strip().lower() for c in categories if c and c.strip()}
    if not allowed:
        return schemes
    return [
        s
        for s in schemes
        if str(s.get("category", "")).strip().lower() in allowed
    ]


def get_scheme_details(db: Session, scheme_id: UUID) -> dict[str, Any] | None:
    """Read-only tool retrieving complete details and required documents for one scheme."""
    scheme = SchemeRepository(db).get_by_id(scheme_id)
    if not scheme or not scheme.is_active:
        return None
    data = _scheme_to_dict(scheme)
    data["required_documents"] = [
        {
            "document_name": d.document_name,
            "description": d.description,
            "is_mandatory": d.is_mandatory,
        }
        for d in scheme.documents
    ]
    return data


def verify_scheme_source(
    scheme_dict: dict[str, Any],
    approved_domains: list[str] | None = None,
) -> SourceVerificationOutput:
    """Verify official URL domain and completeness/freshness status of a scheme record."""
    domains = approved_domains or get_settings().approved_domains_list
    official_url = str(scheme_dict.get("official_url") or "").strip()
    source_url = str(scheme_dict.get("source_url") or "").strip()
    status = str(scheme_dict.get("verification_status") or "needs_review").strip().lower()

    warnings: list[str] = []
    official_ok = is_approved_source_url(official_url, domains) if official_url else False
    source_ok = is_approved_source_url(source_url, domains) if source_url else False

    if not official_ok:
        warnings.append("Official portal URL is missing or outside approved government domains.")
    if not source_ok:
        warnings.append("Source reference URL could not be verified on approved domains.")
    if status != "verified":
        warnings.append("Scheme record is flagged for administrator review; verify latest rules on official portal.")

    return SourceVerificationOutput(
        is_valid_official_source=official_ok,
        verification_status=status,
        warnings=warnings,
    )


def rank_schemes(
    *,
    schemes: list[dict[str, Any]],
    citizen_context: dict[str, Any],
    intent_summary: dict[str, Any],
    retrieved_chunks: list[dict[str, Any]],
    top_k: int = 6,
) -> list[dict[str, Any]]:
    """
    Transparent, explainable multi-factor ranking of candidate schemes.

    Does NOT use protected demographic attributes (e.g. gender/marital status) to
    exclude or penalize citizens, and does NOT treat similarity as eligibility probability.
    """
    chunk_sim_by_scheme: dict[str, float] = {}
    for chunk in retrieved_chunks:
        sid = str(chunk.get("metadata", {}).get("scheme_id") or "")
        if not sid:
            continue
        sim = float(chunk.get("similarity", 0.0))
        if sim > chunk_sim_by_scheme.get(sid, 0.0):
            chunk_sim_by_scheme[sid] = sim

    target_state = (
        intent_summary.get("target_state") or citizen_context.get("state") or ""
    ).strip().lower()
    detected_categories = {
        c.strip().lower() for c in (intent_summary.get("detected_categories") or []) if c
    }
    selected_categories = {
        c.strip().lower() for c in (intent_summary.get("selected_categories") or []) if c
    }
    all_interest_cats = detected_categories | selected_categories
    benefit_terms = [str(b).lower() for b in (intent_summary.get("benefit_types") or []) if b]
    query_terms = [
        t.lower()
        for t in str(intent_summary.get("search_query") or "").split()
        if len(t) > 2
    ]

    occupation_cat = str(citizen_context.get("occupation_category") or "").replace("_", " ").lower()
    occupation_text = str(citizen_context.get("occupation") or "").lower()
    qualification = str(citizen_context.get("highest_qualification") or "").replace("_", " ").lower()
    is_studying = bool(citizen_context.get("currently_studying"))

    ranked: list[dict[str, Any]] = []
    for scheme in schemes:
        sid = str(scheme["scheme_id"])
        searchable_blob = " ".join(
            str(scheme.get(k) or "")
            for k in (
                "scheme_name",
                "description",
                "category",
                "benefits",
                "target_beneficiaries",
                "eligibility_summary",
                "education_conditions",
                "occupation_conditions",
            )
        ).lower()

        # 1. Location relevance
        app_state = (scheme.get("applicable_state") or "").strip().lower()
        if target_state and app_state == target_state:
            loc_score = 1.0
        elif not app_state or app_state == "all india":
            loc_score = 0.75
        elif target_state and app_state != target_state:
            loc_score = 0.1
        else:
            loc_score = 0.6

        # 2. Occupation relevance
        occ_cond = str(scheme.get("occupation_conditions") or "").lower()
        occ_score = 0.3
        if occupation_cat and (occupation_cat in searchable_blob or occupation_cat in occ_cond):
            occ_score = 1.0
        elif occupation_text and occupation_text in searchable_blob:
            occ_score = 0.9
        elif "farmer" in occupation_cat and ("farmer" in searchable_blob or "kisan" in searchable_blob):
            occ_score = 1.0
        elif "student" in occupation_cat and ("student" in searchable_blob or "scholarship" in searchable_blob):
            occ_score = 1.0
        elif not occ_cond:
            occ_score = 0.5

        # 3. Education relevance
        edu_cond = str(scheme.get("education_conditions") or "").lower()
        edu_score = 0.4
        if is_studying and ("student" in searchable_blob or "scholarship" in searchable_blob or edu_cond):
            edu_score = 1.0
        elif qualification and qualification in searchable_blob:
            edu_score = 0.85
        elif scheme.get("category", "").lower() == "education" and (is_studying or "student" in occupation_cat):
            edu_score = 0.95

        # 4. Interest / category / keyword match
        scheme_cat = str(scheme.get("category") or "").strip().lower()
        interest_score = 0.35
        if all_interest_cats and scheme_cat in all_interest_cats:
            interest_score = 1.0
        elif benefit_terms and any(term in searchable_blob for term in benefit_terms):
            interest_score = 0.8
        elif query_terms:
            overlap = sum(1 for t in query_terms if t in searchable_blob)
            interest_score = min(1.0, 0.35 + overlap * 0.15)

        # 5. Semantic similarity from ChromaDB
        sem_score = chunk_sim_by_scheme.get(sid, 0.0)

        # 6. Source reliability
        ver_status = str(scheme.get("verification_status") or "needs_review").lower()
        rel_score = 1.0 if ver_status == "verified" else 0.65 if ver_status == "needs_review" else 0.3

        overall = round(
            0.22 * loc_score
            + 0.18 * occ_score
            + 0.15 * edu_score
            + 0.22 * interest_score
            + 0.15 * sem_score
            + 0.08 * rel_score,
            4,
        )

        enriched = dict(scheme)
        enriched["ranking_signals"] = {
            "location_relevance": round(loc_score, 3),
            "occupation_relevance": round(occ_score, 3),
            "education_relevance": round(edu_score, 3),
            "interest_match": round(interest_score, 3),
            "semantic_similarity": round(sem_score, 3),
            "source_reliability": round(rel_score, 3),
            "overall_score": overall,
        }
        ranked.append(enriched)

    ranked.sort(key=lambda item: item["ranking_signals"]["overall_score"], reverse=True)
    return ranked[:top_k]
