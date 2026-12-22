from uuid import UUID

from sqlalchemy.orm import Session

from app.agents.state import DiscoveryAgentState
from app.agents.tools.retrieval_tools import retrieve_scheme_documents
from app.agents.tools.scheme_tools import (
    _scheme_to_dict,
    filter_by_location,
    search_schemes,
    verify_scheme_source,
)
from app.rag.vector_store import SchemeVectorStore
from app.repositories.scheme_repository import SchemeRepository


def make_scheme_retrieval_node(db: Session, vector_store: SchemeVectorStore):
    """Create Node 3: Hybrid PostgreSQL + ChromaDB RAG Scheme Retrieval Agent."""

    def scheme_retrieval_node(state: DiscoveryAgentState) -> dict:
        attempt = int(state.get("retrieval_attempts") or 0) + 1
        broaden = bool(state.get("broaden_search"))
        intent = state.get("intent_summary") or {}
        search_query = state.get("search_query") or "government schemes"
        top_k = int(state.get("top_k") or 6)

        target_state = None if broaden else intent.get("target_state")
        explicit_categories = list(state.get("selected_categories") or [])
        # When user explicitly filters categories, enforce them; otherwise search broadly in location
        filter_categories = explicit_categories if (explicit_categories and not broaden) else []

        sql_candidates = search_schemes(
            db,
            query=search_query,
            state=target_state,
            categories=filter_categories,
            limit=30,
        )

        rag_category = filter_categories[0] if len(filter_categories) == 1 else None
        chunks = retrieve_scheme_documents(
            vector_store,
            query_text=search_query,
            top_k=max(8, top_k * 2),
            applicable_state=target_state,
            category=rag_category,
        )

        # Merge any schemes surfaced by ChromaDB that weren't in initial SQL list
        candidates_by_id = {str(s["scheme_id"]): s for s in sql_candidates}
        missing_ids: list[UUID] = []
        for chunk in chunks:
            sid = str(chunk.get("metadata", {}).get("scheme_id") or "")
            if sid and sid not in candidates_by_id:
                try:
                    missing_ids.append(UUID(sid))
                except ValueError:
                    continue

        if missing_ids:
            extra_schemes = SchemeRepository(db).get_by_ids(list(dict.fromkeys(missing_ids)))
            for s in extra_schemes:
                s_dict = _scheme_to_dict(s)
                candidates_by_id[s_dict["scheme_id"]] = s_dict

        deduped_candidates = list(candidates_by_id.values())
        if target_state:
            deduped_candidates = filter_by_location(deduped_candidates, target_state)

        citizen_ctx = state.get("citizen_context") or {}
        eff_occ_cat = str(citizen_ctx.get("occupation_category") or "").strip().lower()
        raw_query_lower = str(state.get("query_text") or "").strip().lower()
        explicit_cross_topic = bool(
            raw_query_lower
            and any(
                tok in raw_query_lower
                for tok in (
                    "scholarship",
                    "student",
                    "sukanya",
                    "girl child",
                    "pension",
                    "aasara",
                    "housing",
                    "pmay",
                    "health",
                    "pmjay",
                    "artisan",
                    "vishwakarma",
                )
            )
        )
        if eff_occ_cat and not explicit_cross_topic and not filter_categories:
            from app.repositories.eligibility_rule_repository import EligibilityRuleRepository
            from app.repositories.profile_repository import ProfileRepository
            from app.repositories.user_repository import UserRepository
            from app.services.eligibility_engine import extract_mapped_profile_data
            from app.services.profile_service import ProfileService
            from app.services.scheme_service import SchemeService

            scheme_repo = SchemeRepository(db)
            scheme_svc = SchemeService(scheme_repo)
            rule_repo = EligibilityRuleRepository(db)
            structured_profile = ProfileService(
                ProfileRepository(db),
                UserRepository(db),
            ).get_structured_profile_for_user(UUID(state["user_id"]))
            mapped_profile = (
                extract_mapped_profile_data(structured_profile)
                if structured_profile
                else {}
            )
            mapped_profile["occupation.occupation_category"] = eff_occ_cat
            occ_text = str(citizen_ctx.get("occupation") or "")

            eligible_candidates: list[dict] = []
            for cand in deduped_candidates:
                try:
                    sid = UUID(str(cand["scheme_id"]))
                except ValueError:
                    continue
                scheme_obj = scheme_repo.get_by_id(sid)
                if not scheme_obj:
                    continue
                rules = rule_repo.list_by_scheme(sid)
                ok, _, _ = scheme_svc._evaluate_scheme_for_occupation(
                    scheme=scheme_obj,
                    rules=rules,
                    occ_cat=eff_occ_cat,
                    occ_text=occ_text,
                    mapped_profile=mapped_profile,
                    has_profile=bool(structured_profile),
                )
                if ok:
                    eligible_candidates.append(cand)
            deduped_candidates = eligible_candidates

        for candidate in deduped_candidates:
            ver = verify_scheme_source(candidate)
            candidate["source_verification"] = ver.model_dump()

        stages = list(state.get("agent_stages") or [])
        stages.append(
            {
                "stage": "scheme_retrieval",
                "title": "Retrieved Verified Schemes & RAG Context",
                "status": "completed",
                "detail": (
                    f"Attempt {attempt}: found {len(deduped_candidates)} candidate schemes and "
                    f"{len(chunks)} supporting document chunks."
                ),
            }
        )

        return {
            "candidate_schemes": deduped_candidates,
            "retrieved_chunks": chunks,
            "retrieval_attempts": attempt,
            "agent_stages": stages,
        }

    return scheme_retrieval_node
