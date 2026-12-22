import logging
from typing import Any
from uuid import UUID

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agents.document_autofill.state import DocumentAgentState
from app.core.config import get_settings
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.repositories.ocr_repository import OcrRepository
from app.services.file_storage_service import FileStorageBackend, get_file_storage_service

logger = logging.getLogger(__name__)


def build_document_agent_graph(
    *,
    db: Session,
    user: User,
    storage: FileStorageBackend | None = None,
    ocr_service: Any = None,
):
    """Compile the LangGraph workflow for Document OCR Extraction & DB Persistence."""
    doc_repo = DocumentRepository(db)
    ocr_repo = OcrRepository(db)
    resolved_storage = storage or get_file_storage_service()

    def load_document(state: DocumentAgentState) -> dict[str, Any]:
        doc_uuid = UUID(state["document_id"])
        doc = doc_repo.get_by_id_and_user(doc_uuid, user.id)
        stages = list(state.get("agent_stages") or [])
        if not doc:
            stages.append({"agent": "document_agent", "stage": "load_document", "status": "not_found"})
            return {
                "document_found": False,
                "error": "Document not found for user.",
                "agent_stages": stages,
            }
        stages.append(
            {
                "agent": "document_agent",
                "stage": "load_document",
                "status": "ok",
                "document_type": doc.document_type,
            }
        )
        return {
            "document_found": True,
            "document_type": doc.document_type,
            "agent_stages": stages,
        }

    def extract_ocr_data(state: DocumentAgentState) -> dict[str, Any]:
        stages = list(state.get("agent_stages") or [])
        if not state.get("document_found"):
            return {"agent_stages": stages}

        from app.services.ocr_service import OcrService

        svc = ocr_service or OcrService(
            doc_repo=doc_repo,
            ocr_repo=ocr_repo,
            storage=resolved_storage,
        )
        doc_uuid = UUID(state["document_id"])
        job_detail = svc.process_document(
            user=user,
            document_id=doc_uuid,
            auto_confirm=True,
        )
        extracted_data = getattr(job_detail, "extracted_data", None)
        fields = dict(getattr(extracted_data, "confirmed_fields", None) or {})
        stages.append(
            {
                "agent": "document_agent",
                "stage": "extract_ocr_data",
                "status": job_detail.processing_status,
                "engine": job_detail.ocr_engine,
                "extracted_field_count": sum(1 for v in fields.values() if v not in (None, "")),
            }
        )
        return {
            "ocr_job_id": str(job_detail.id),
            "extracted_record_id": str(extracted_data.id) if extracted_data else None,
            "extracted_fields": fields,
            "agent_stages": stages,
        }

    def verify_database_storage(state: DocumentAgentState) -> dict[str, Any]:
        stages = list(state.get("agent_stages") or [])
        if not state.get("document_found"):
            return {"stored_in_db": False, "agent_stages": stages}

        doc_uuid = UUID(state["document_id"])
        jobs = ocr_repo.list_jobs_by_document_and_user(doc_uuid, user.id)
        has_db_record = any(j.extracted_record is not None for j in jobs)
        stages.append(
            {
                "agent": "document_agent",
                "stage": "verify_database_storage",
                "status": "stored" if has_db_record else "empty",
            }
        )
        logger.info(
            "DocumentAgent finished doc_id=%s stored_in_db=%s fields=%d",
            state["document_id"],
            has_db_record,
            len([v for v in (state.get("extracted_fields") or {}).values() if v not in (None, "")]),
        )
        return {"stored_in_db": has_db_record, "agent_stages": stages}

    graph = StateGraph(DocumentAgentState)
    graph.add_node("load_document", load_document)
    graph.add_node("extract_ocr_data", extract_ocr_data)
    graph.add_node("verify_database_storage", verify_database_storage)

    graph.add_edge(START, "load_document")
    graph.add_edge("load_document", "extract_ocr_data")
    graph.add_edge("extract_ocr_data", "verify_database_storage")
    graph.add_edge("verify_database_storage", END)
    return graph.compile()


def run_document_agent(
    *,
    db: Session,
    user: User,
    document_id: UUID,
    storage: FileStorageBackend | None = None,
    ocr_service: Any = None,
) -> DocumentAgentState:
    """Execute DocumentAgent: extract data from an uploaded document via OCR and store it in DB."""
    settings = get_settings()
    compiled = build_document_agent_graph(
        db=db,
        user=user,
        storage=storage,
        ocr_service=ocr_service,
    )
    initial_state: DocumentAgentState = {
        "user_id": str(user.id),
        "document_id": str(document_id),
        "agent_stages": [],
    }
    return compiled.invoke(initial_state, {"recursion_limit": settings.AGENT_RECURSION_LIMIT})
