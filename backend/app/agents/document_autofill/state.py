from typing import Any, TypedDict


class DocumentAgentState(TypedDict, total=False):
    """LangGraph state shared across the Document OCR Extraction & DB Persistence agent."""

    user_id: str
    document_id: str
    document_type: str
    document_found: bool
    ocr_job_id: str | None
    extracted_record_id: str | None
    extracted_fields: dict[str, Any]
    stored_in_db: bool
    error: str | None
    agent_stages: list[dict[str, Any]]


class RetrievingAgentState(TypedDict, total=False):
    """LangGraph state shared across the Database Retrieval & Application Form Auto-Fill agent."""

    user_id: str
    scheme_id: str
    application_id: str | None
    reuse_existing_draft: bool

    # Stage 1: Backfill check via Document Agent
    documents_checked: int
    documents_extracted_now: int

    # Stage 2: Retrieved from Database
    retrieved_document_records_count: int
    has_citizen_profile: bool

    # Stage 3: Filled Form Output
    filled_field_count: int
    autofill_from_documents_count: int
    autofill_from_profile_count: int
    application_obj: Any
    agent_stages: list[dict[str, Any]]
