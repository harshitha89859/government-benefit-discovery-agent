from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SchemeCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category_name: str
    description: str | None


class SchemeDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scheme_id: UUID
    document_name: str
    description: str | None
    is_mandatory: bool
    document_type: str
    source_url: str | None


class SchemeSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scheme_code: str | None
    scheme_name: str
    description: str
    department: str
    scheme_level: str
    applicable_state: str | None
    category: str
    benefits: str
    eligibility_summary: str
    official_url: str
    source_url: str
    verification_status: str
    last_verified_at: datetime | None
    is_active: bool


class SchemeDetailResponse(SchemeSummaryResponse):
    target_beneficiaries: str
    income_conditions: str | None
    age_conditions: str | None
    education_conditions: str | None
    occupation_conditions: str | None
    application_procedure: str
    documents: list[SchemeDocumentResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class SchemeListResponse(BaseModel):
    items: list[SchemeSummaryResponse]
    total: int


class EligibleSchemeItemResponse(SchemeSummaryResponse):
    eligibility_match: str = "eligible"
    match_reason: str = ""


class EligibleSchemesResponse(BaseModel):
    occupation_category: str | None = None
    occupation: str | None = None
    has_profile: bool = False
    items: list[EligibleSchemeItemResponse]
    total: int


class SchemeIngestRequest(BaseModel):
    """Admin ingestion request supporting seed catalog and/or approved official URLs."""

    include_verified_catalog: bool = True
    source_urls: list[str] = Field(default_factory=list)
    force_reindex: bool = False


class IngestionJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: str
    sources_processed: int
    chunks_indexed: int
    duplicates_skipped: int
    flagged_for_review: int
    details: dict | None = None
    error_message: str | None = None
    started_at: datetime
    completed_at: datetime | None
