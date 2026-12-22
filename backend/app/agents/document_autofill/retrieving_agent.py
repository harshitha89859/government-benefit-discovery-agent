import logging
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agents.document_autofill.document_agent import run_document_agent
from app.agents.document_autofill.state import RetrievingAgentState
from app.core.config import get_settings
from app.models.citizen_application import CitizenApplication
from app.models.user import User
from app.rag.seed_application_forms import ensure_form_for_scheme
from app.repositories.application_repository import ApplicationRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.ocr_repository import OcrRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.scheme_repository import SchemeRepository
from app.schemas.application import ApplicationStatusEnum, FieldProvenanceSourceEnum
from app.services.application_mapping_service import (
    compute_autofill_for_form,
    validate_application_fields,
)
from app.services.file_storage_service import FileStorageBackend, get_file_storage_service

logger = logging.getLogger(__name__)


def build_retrieving_agent_graph(
    *,
    db: Session,
    user: User,
    storage: FileStorageBackend | None = None,
):
    """Compile the LangGraph workflow for retrieving stored DB document data and filling application forms."""
    app_repo = ApplicationRepository(db)
    scheme_repo = SchemeRepository(db)
    profile_repo = ProfileRepository(db)
    ocr_repo = OcrRepository(db)
    doc_repo = DocumentRepository(db)
    resolved_storage = storage or get_file_storage_service()

    def _needs_reextraction(doc, existing_jobs) -> bool:
        if not existing_jobs:
            return True
        latest = existing_jobs[0]
        rec = latest.extracted_record
        if latest.processing_status == "failed":
            return True
        # Re-process jobs created by the legacy Otsu pipeline when key fields were missed
        used_legacy_otsu = "opencv_otsu_threshold" in (latest.preprocessing_steps or [])
        if rec is None:
            return True
        if not rec.confirmed_fields:
            return used_legacy_otsu or not (latest.extracted_text and latest.extracted_text.strip())
        cf = rec.confirmed_fields or {}
        cert = str(cf.get("certificate_number") or "")
        if cert and not any(ch.isdigit() for ch in cert):
            return True
        if used_legacy_otsu:
            if doc.document_type == "income_certificate" and (
                cf.get("annual_income") is None or cf.get("district") is None
            ):
                return True
            if doc.document_type == "educational_certificate" and (
                not cf.get("institution_name") or not cf.get("qualification")
            ):
                return True
        return False

    def ensure_documents_extracted(state: RetrievingAgentState) -> dict[str, Any]:
        stages = list(state.get("agent_stages") or [])
        docs = doc_repo.list_by_user(user.id)
        force_recheck = bool(state.get("application_id"))

        extracted_now = 0
        for doc in docs:
            existing_jobs = ocr_repo.list_jobs_by_document_and_user(doc.id, user.id)
            if not force_recheck and not _needs_reextraction(doc, existing_jobs):
                continue
            if force_recheck and existing_jobs:
                latest_rec = existing_jobs[0].extracted_record
                # Avoid re-running OCR unnecessarily if existing extraction already has rich valid fields
                if not _needs_reextraction(doc, existing_jobs):
                    continue
            try:
                res = run_document_agent(
                    db=db,
                    user=user,
                    document_id=doc.id,
                    storage=resolved_storage,
                )
                if res.get("stored_in_db"):
                    extracted_now += 1
            except Exception as exc:
                logger.warning("RetrievingAgent backfill via DocumentAgent failed for doc=%s: %s", doc.id, exc)

        stages.append(
            {
                "agent": "retrieving_agent",
                "stage": "ensure_documents_extracted",
                "documents_checked": len(docs),
                "documents_extracted_now": extracted_now,
            }
        )
        return {
            "documents_checked": len(docs),
            "documents_extracted_now": extracted_now,
            "agent_stages": stages,
        }

    def retrieve_and_fill_form(state: RetrievingAgentState) -> dict[str, Any]:
        stages = list(state.get("agent_stages") or [])
        scheme_uuid = UUID(state["scheme_id"])
        app_id_str = state.get("application_id")
        reuse_existing = bool(state.get("reuse_existing_draft", True))

        scheme = scheme_repo.get_by_id(scheme_uuid)
        if not scheme or not scheme.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Government scheme not found.",
            )

        form = app_repo.get_form_by_scheme_id(scheme.id)
        if not form:
            form = ensure_form_for_scheme(db, scheme)

        existing_app: CitizenApplication | None = None
        if app_id_str:
            existing_app = app_repo.get_application_by_id_and_user(UUID(app_id_str), user.id)
            if not existing_app:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Application draft not found.",
                )
            if existing_app.status == ApplicationStatusEnum.CONFIRMED.value:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Confirmed applications cannot be overwritten. Save as draft or start a new preparation draft.",
                )
        elif reuse_existing:
            existing_app = app_repo.get_latest_draft_for_scheme_and_user(scheme.id, user.id)
            if existing_app and existing_app.status == ApplicationStatusEnum.CONFIRMED.value:
                stages.append(
                    {
                        "agent": "retrieving_agent",
                        "stage": "retrieve_and_fill_form",
                        "status": "returned_confirmed_application",
                    }
                )
                return {"application_obj": existing_app, "agent_stages": stages}

        # Retrieve persisted user profile and stored document extraction records from database
        profile = profile_repo.get_by_user_id(user.id)
        confirmed_ocr = ocr_repo.list_confirmed_by_user(user.id)

        fields = existing_app.form.fields if existing_app and existing_app.form else form.fields
        raw_values, sources = compute_autofill_for_form(
            user=user,
            profile=profile,
            confirmed_records=confirmed_ocr,
            form_fields=fields,
            existing_values=existing_app.field_values if existing_app else None,
            existing_sources=existing_app.field_sources if existing_app else None,
        )
        normalized_vals, val_summary, suggested_status = validate_application_fields(fields, raw_values)

        if existing_app:
            existing_app.field_values = normalized_vals
            existing_app.field_sources = sources
            existing_app.validation_summary = val_summary
            existing_app.completion_percentage = val_summary["completion_percentage"]
            existing_app.status = suggested_status
            saved_app = app_repo.save_application(existing_app)
        else:
            new_app = CitizenApplication(
                user_id=user.id,
                scheme_id=scheme.id,
                form_id=form.id,
                status=suggested_status,
                field_values=normalized_vals,
                field_sources=sources,
                validation_summary=val_summary,
                completion_percentage=val_summary["completion_percentage"],
                citizen_acknowledged=False,
            )
            saved_app = app_repo.create_application(new_app)

        doc_filled = sum(
            1
            for meta in (sources or {}).values()
            if (meta or {}).get("source") == FieldProvenanceSourceEnum.CONFIRMED_OCR.value
        )
        profile_filled = sum(
            1
            for meta in (sources or {}).values()
            if (meta or {}).get("source") == FieldProvenanceSourceEnum.CITIZEN_PROFILE.value
        )
        stages.append(
            {
                "agent": "retrieving_agent",
                "stage": "retrieve_and_fill_form",
                "retrieved_document_records_count": len(confirmed_ocr),
                "autofill_from_documents_count": doc_filled,
                "autofill_from_profile_count": profile_filled,
            }
        )
        logger.info(
            "RetrievingAgent filled application app_id=%s scheme_id=%s doc_records=%d doc_fields=%d profile_fields=%d",
            saved_app.id,
            scheme.id,
            len(confirmed_ocr),
            doc_filled,
            profile_filled,
        )
        return {
            "retrieved_document_records_count": len(confirmed_ocr),
            "has_citizen_profile": profile is not None,
            "filled_field_count": doc_filled + profile_filled,
            "autofill_from_documents_count": doc_filled,
            "autofill_from_profile_count": profile_filled,
            "application_obj": saved_app,
            "agent_stages": stages,
        }

    graph = StateGraph(RetrievingAgentState)
    graph.add_node("ensure_documents_extracted", ensure_documents_extracted)
    graph.add_node("retrieve_and_fill_form", retrieve_and_fill_form)

    graph.add_edge(START, "ensure_documents_extracted")
    graph.add_edge("ensure_documents_extracted", "retrieve_and_fill_form")
    graph.add_edge("retrieve_and_fill_form", END)
    return graph.compile()


def run_retrieving_agent(
    *,
    db: Session,
    user: User,
    scheme_id: UUID,
    application_id: UUID | None = None,
    reuse_existing_draft: bool = True,
    storage: FileStorageBackend | None = None,
) -> RetrievingAgentState:
    """Execute RetrievingAgent: retrieve DB-stored OCR & profile data and fill the application form."""
    settings = get_settings()
    compiled = build_retrieving_agent_graph(
        db=db,
        user=user,
        storage=storage,
    )
    initial_state: RetrievingAgentState = {
        "user_id": str(user.id),
        "scheme_id": str(scheme_id),
        "application_id": str(application_id) if application_id else None,
        "reuse_existing_draft": reuse_existing_draft,
        "agent_stages": [],
    }
    return compiled.invoke(initial_state, {"recursion_limit": settings.AGENT_RECURSION_LIMIT})
