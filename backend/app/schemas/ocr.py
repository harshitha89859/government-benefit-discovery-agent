from datetime import date, datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.citizen_document import DocumentTypeEnum

OCR_AUTHENTICITY_DISCLAIMER = (
    "OCR extracts text and structured fields for your convenience only. "
    "It does not verify document authenticity or replace official government verification."
)


class OcrProcessingStatusEnum(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    NEEDS_REVIEW = "needs_review"
    CONFIRMED = "confirmed"
    FAILED = "failed"


class OcrReviewStatusEnum(str, Enum):
    PENDING_REVIEW = "pending_review"
    DRAFT_SAVED = "draft_saved"
    CONFIRMED = "confirmed"


class FieldSourceEnum(str, Enum):
    OCR = "ocr"
    CITIZEN_EDITED = "citizen_edited"
    MANUAL = "manual"
    MISSING = "missing"


DOCUMENT_TYPE_FIELD_SPECS: dict[str, list[dict[str, Any]]] = {
    DocumentTypeEnum.AADHAAR_CARD.value: [
        {"key": "citizen_name", "label": "Citizen Name", "type": "text", "required": True},
        {"key": "certificate_number", "label": "Reference / ID Number", "type": "text", "required": True},
        {"key": "date_of_birth", "label": "Date of Birth", "type": "date", "required": False},
        {"key": "gender", "label": "Gender", "type": "text", "required": False},
        {"key": "issuing_authority", "label": "Issuing Authority", "type": "text", "required": False},
        {"key": "address", "label": "Address", "type": "text", "required": False},
        {"key": "mandal", "label": "Mandal / Taluk", "type": "text", "required": False},
        {"key": "district", "label": "District", "type": "text", "required": False},
        {"key": "state", "label": "State", "type": "text", "required": False},
        {"key": "pincode", "label": "PIN Code", "type": "text", "required": False},
    ],
    DocumentTypeEnum.INCOME_CERTIFICATE.value: [
        {"key": "citizen_name", "label": "Citizen Name", "type": "text", "required": True},
        {"key": "certificate_number", "label": "Certificate Number", "type": "text", "required": True},
        {"key": "annual_income", "label": "Annual Income (INR)", "type": "number", "required": True},
        {"key": "issuing_authority", "label": "Issuing Authority", "type": "text", "required": True},
        {"key": "issue_date", "label": "Issue Date", "type": "date", "required": True},
        {"key": "expiry_date", "label": "Expiry Date", "type": "date", "required": False},
        {"key": "address", "label": "Address", "type": "text", "required": False},
        {"key": "mandal", "label": "Mandal / Taluk", "type": "text", "required": False},
        {"key": "district", "label": "District", "type": "text", "required": False},
        {"key": "state", "label": "State", "type": "text", "required": False},
        {"key": "pincode", "label": "PIN Code", "type": "text", "required": False},
    ],
    DocumentTypeEnum.RESIDENCE_CERTIFICATE.value: [
        {"key": "citizen_name", "label": "Citizen Name", "type": "text", "required": True},
        {"key": "address", "label": "Residential Address", "type": "text", "required": True},
        {"key": "mandal", "label": "Mandal / Taluk", "type": "text", "required": False},
        {"key": "district", "label": "District", "type": "text", "required": True},
        {"key": "state", "label": "State", "type": "text", "required": True},
        {"key": "pincode", "label": "PIN Code", "type": "text", "required": False},
        {"key": "certificate_number", "label": "Certificate Number", "type": "text", "required": True},
        {"key": "issue_date", "label": "Issue Date", "type": "date", "required": True},
    ],
    DocumentTypeEnum.EDUCATIONAL_CERTIFICATE.value: [
        {"key": "student_name", "label": "Student Name", "type": "text", "required": True},
        {"key": "date_of_birth", "label": "Date of Birth", "type": "date", "required": False},
        {"key": "institution_name", "label": "Institution Name", "type": "text", "required": True},
        {"key": "qualification", "label": "Qualification", "type": "text", "required": True},
        {"key": "course", "label": "Course / Program", "type": "text", "required": True},
        {"key": "completion_year", "label": "Completion Year", "type": "year", "required": True},
        {"key": "certificate_number", "label": "Certificate Number", "type": "text", "required": False},
        {"key": "mandal", "label": "Mandal / Taluk", "type": "text", "required": False},
        {"key": "district", "label": "District", "type": "text", "required": False},
        {"key": "state", "label": "State", "type": "text", "required": False},
        {"key": "pincode", "label": "PIN Code", "type": "text", "required": False},
    ],
    DocumentTypeEnum.CASTE_CERTIFICATE.value: [
        {"key": "citizen_name", "label": "Citizen Name", "type": "text", "required": True},
        {"key": "certificate_number", "label": "Certificate Number", "type": "text", "required": True},
        {"key": "issuing_authority", "label": "Issuing Authority", "type": "text", "required": True},
        {"key": "issue_date", "label": "Issue Date", "type": "date", "required": True},
        {"key": "category", "label": "Caste / Category", "type": "text", "required": False},
        {"key": "address", "label": "Address", "type": "text", "required": False},
        {"key": "mandal", "label": "Mandal / Taluk", "type": "text", "required": False},
        {"key": "district", "label": "District", "type": "text", "required": False},
        {"key": "state", "label": "State", "type": "text", "required": False},
        {"key": "pincode", "label": "PIN Code", "type": "text", "required": False},
    ],
}

DEFAULT_FIELD_SPECS: list[dict[str, Any]] = [
    {"key": "citizen_name", "label": "Citizen Name", "type": "text", "required": True},
    {"key": "certificate_number", "label": "Reference / ID Number", "type": "text", "required": True},
    {"key": "date_of_birth", "label": "Date of Birth", "type": "date", "required": False},
    {"key": "issuing_authority", "label": "Issuing Authority", "type": "text", "required": False},
    {"key": "issue_date", "label": "Issue Date", "type": "date", "required": False},
    {"key": "expiry_date", "label": "Expiry Date", "type": "date", "required": False},
    {"key": "address", "label": "Address", "type": "text", "required": False},
    {"key": "mandal", "label": "Mandal / Taluk", "type": "text", "required": False},
    {"key": "district", "label": "District", "type": "text", "required": False},
    {"key": "state", "label": "State", "type": "text", "required": False},
    {"key": "pincode", "label": "PIN Code", "type": "text", "required": False},
]


def get_field_specs_for_document_type(document_type: str) -> list[dict[str, Any]]:
    return DOCUMENT_TYPE_FIELD_SPECS.get(document_type, DEFAULT_FIELD_SPECS)


def validate_submitted_field_map(document_type: str, raw_fields: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize citizen-submitted or edited OCR structured fields."""
    specs = {spec["key"]: spec for spec in get_field_specs_for_document_type(document_type)}
    normalized: dict[str, Any] = {}
    errors: list[str] = []
    current_year = date.today().year + 1

    for key, value in raw_fields.items():
        if key not in specs:
            # Ignore unknown keys cleanly rather than allowing arbitrary schema injection
            continue
        spec = specs[key]
        if value is None or (isinstance(value, str) and not value.strip()):
            normalized[key] = None
            continue

        field_type = spec["type"]
        if field_type == "date":
            text_val = str(value).strip()
            try:
                parsed_date = date.fromisoformat(text_val)
            except ValueError:
                errors.append(f"{spec['label']} must be a valid YYYY-MM-DD date.")
                continue
            if key == "issue_date" and parsed_date > date.today():
                errors.append(f"{spec['label']} cannot be in the future.")
                continue
            normalized[key] = parsed_date.isoformat()
        elif field_type == "number":
            raw_num = str(value).replace(",", "").strip()
            try:
                num_val = float(raw_num)
            except ValueError:
                errors.append(f"{spec['label']} must be a valid non-negative number.")
                continue
            if num_val < 0:
                errors.append(f"{spec['label']} cannot be negative.")
                continue
            normalized[key] = int(num_val) if num_val.is_integer() else round(num_val, 2)
        elif field_type == "year":
            raw_yr = str(value).strip()
            try:
                yr_val = int(raw_yr)
            except ValueError:
                errors.append(f"{spec['label']} must be a valid 4-digit year.")
                continue
            if yr_val < 1950 or yr_val > current_year:
                errors.append(f"{spec['label']} must be between 1950 and {current_year}.")
                continue
            normalized[key] = yr_val
        else:
            cleaned_text = " ".join(str(value).strip().split())
            if len(cleaned_text) > 300:
                errors.append(f"{spec['label']} must not exceed 300 characters.")
                continue
            normalized[key] = cleaned_text

    if (
        normalized.get("issue_date")
        and normalized.get("expiry_date")
        and normalized["expiry_date"] < normalized["issue_date"]
    ):
        errors.append("Expiry Date cannot be earlier than Issue Date.")

    if errors:
        raise ValueError("; ".join(errors))

    return normalized


class OcrProcessRequest(BaseModel):
    document_type_override: DocumentTypeEnum | None = None
    use_llm_extraction: bool | None = None


class OcrValidationSummary(BaseModel):
    is_valid: bool = True
    missing_fields: list[str] = Field(default_factory=list)
    unreadable_fields: list[str] = Field(default_factory=list)
    invalid_fields: dict[str, str] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class OcrExtractedDataResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ocr_job_id: UUID
    document_id: UUID
    document_type: str
    raw_extracted_fields: dict[str, Any] = Field(default_factory=dict)
    citizen_edited_fields: dict[str, Any] = Field(default_factory=dict)
    confirmed_fields: dict[str, Any] | None = None
    effective_fields: dict[str, Any] = Field(default_factory=dict)
    field_specs: list[dict[str, Any]] = Field(default_factory=list)
    field_metadata: dict[str, Any] = Field(default_factory=dict)
    validation_summary: OcrValidationSummary = Field(default_factory=OcrValidationSummary)
    review_status: str
    is_confirmed: bool
    confirmed_at: datetime | None = None


class OcrJobSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    document_title: str
    document_type: str
    ocr_engine: str
    extraction_method: str
    processing_status: str
    page_count: int
    confidence_score: float | None = None
    low_confidence_flag: bool = False
    review_status: str | None = None
    is_confirmed: bool = False
    error_message: str | None = None
    processed_at: datetime


class OcrJobDetailResponse(OcrJobSummaryResponse):
    original_filename: str
    mime_type: str
    preprocessing_steps: list[str] = Field(default_factory=list)
    extracted_text: str | None = None
    ocr_warnings: list[str] = Field(default_factory=list)
    extracted_data: OcrExtractedDataResponse | None = None
    authenticity_disclaimer: str = OCR_AUTHENTICITY_DISCLAIMER


class OcrJobListResponse(BaseModel):
    items: list[OcrJobSummaryResponse] = Field(default_factory=list)
    total: int = 0


class OcrReviewUpdateRequest(BaseModel):
    fields: dict[str, Any] = Field(default_factory=dict)

    @field_validator("fields")
    @classmethod
    def check_fields_dict(cls, value: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(value, dict):
            raise ValueError("Fields must be a JSON object.")
        return value


class OcrConfirmRequest(BaseModel):
    fields: dict[str, Any] | None = None
    acknowledge_accuracy: bool = True

    @field_validator("acknowledge_accuracy")
    @classmethod
    def must_acknowledge(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Explicit citizen confirmation is required before saving confirmed data.")
        return value


class ConfirmedAutofillRecord(BaseModel):
    ocr_job_id: UUID
    document_id: UUID
    document_title: str
    document_type: str
    confirmed_fields: dict[str, Any] = Field(default_factory=dict)
    confirmed_at: datetime


class ConfirmedAutofillResponse(BaseModel):
    citizen_user_id: UUID
    profile_overwrite_policy: str = "manual_review_required_never_auto_overwrite"
    records: list[ConfirmedAutofillRecord] = Field(default_factory=list)
    merged_autofill_fields: dict[str, Any] = Field(default_factory=dict)
