from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status

from app.models.citizen_document import CitizenDocument
from app.models.scheme_document_requirement import SchemeDocumentRequirement
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.repositories.document_requirement_repository import DocumentRequirementRepository
from app.repositories.scheme_repository import SchemeRepository
from app.schemas.citizen_document import DocumentStatusEnum
from app.schemas.scheme_document_requirement import (
    ChecklistItemResponse,
    SchemeDocumentChecklistResponse,
    SchemeDocumentCompletionResponse,
    SchemeDocumentRequirementCreateRequest,
    SchemeDocumentRequirementResponse,
    SchemeDocumentRequirementUpdateRequest,
)
from app.services.document_service import resolve_effective_status

STATUS_PRIORITY = {
    DocumentStatusEnum.VERIFIED.value: 6,
    DocumentStatusEnum.PENDING_VERIFICATION.value: 5,
    DocumentStatusEnum.UPLOADED.value: 4,
    DocumentStatusEnum.NEEDS_REPLACEMENT.value: 3,
    DocumentStatusEnum.REJECTED.value: 2,
    DocumentStatusEnum.EXPIRED.value: 1,
}


DOCUMENT_MATCH_SYNONYMS: dict[str, tuple[str, ...]] = {
    "aadhaar_card": ("aadhaar", "aadhar", "uidai"),
    "income_certificate": ("income",),
    "caste_certificate": ("caste", "community"),
    "residence_certificate": ("residence", "domicile", "address"),
    "ration_card": ("ration", "food security"),
    "land_ownership_document": ("land", "pattadar", "ror", "dharani", "passbook"),
    "bank_passbook": ("bank", "passbook", "ifsc", "dbt"),
    "educational_certificate": ("marksheet", "bonafide", "study", "education", "ssc", "hall ticket", "school"),
    "disability_certificate": ("disability", "sadarem"),
    "birth_certificate": ("birth",),
    "photograph": ("photo", "photograph"),
}


def _select_best_matching_document(
    req: SchemeDocumentRequirement,
    user_docs: list[CitizenDocument],
) -> tuple[CitizenDocument | None, str]:
    req_type = req.document_type.strip().lower()
    req_name = req.document_name.strip().lower()
    synonyms = DOCUMENT_MATCH_SYNONYMS.get(req_type, ())

    candidates: list[tuple[int, CitizenDocument, str]] = []
    for doc in user_docs:
        doc_type = doc.document_type.strip().lower()
        doc_title = doc.document_title.strip().lower()
        type_match = doc_type == req_type
        title_match = req_name in doc_title or doc_title in req_name
        synonym_match = bool(synonyms) and any(tok in doc_title for tok in synonyms)
        if type_match or title_match or synonym_match:
            effective_status, _ = resolve_effective_status(doc)
            priority = STATUS_PRIORITY.get(effective_status, 0)
            # Prefer exact document_type match over loose title synonym match
            match_score = 2 if type_match else 1
            candidates.append((match_score * 10 + priority, doc, effective_status))

    if not candidates:
        return None, DocumentStatusEnum.NOT_UPLOADED.value

    candidates.sort(key=lambda item: (item[0], item[1].uploaded_at), reverse=True)
    _, best_doc, best_status = candidates[0]
    return best_doc, best_status


class DocumentRequirementService:
    """Manages scheme document requirements, citizen checklists, and completion metrics."""

    def __init__(
        self,
        scheme_repo: SchemeRepository,
        req_repo: DocumentRequirementRepository,
        doc_repo: DocumentRepository,
    ) -> None:
        self.scheme_repo = scheme_repo
        self.req_repo = req_repo
        self.doc_repo = doc_repo

    def _require_scheme(self, scheme_id: UUID):
        scheme = self.scheme_repo.get_by_id(scheme_id)
        if not scheme or not scheme.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Government scheme not found.",
            )
        return scheme

    def list_scheme_requirements(self, scheme_id: UUID) -> list[SchemeDocumentRequirementResponse]:
        self._require_scheme(scheme_id)
        reqs = self.req_repo.list_by_scheme(scheme_id)
        return [SchemeDocumentRequirementResponse.model_validate(r) for r in reqs]

    def get_scheme_checklist(
        self,
        *,
        user: User,
        scheme_id: UUID,
    ) -> SchemeDocumentChecklistResponse:
        scheme = self._require_scheme(scheme_id)
        reqs = self.req_repo.list_by_scheme(scheme_id)
        user_docs = self.doc_repo.list_by_user(user.id)

        mandatory_items: list[ChecklistItemResponse] = []
        optional_items: list[ChecklistItemResponse] = []

        mandatory_verified = 0
        mandatory_uploaded = 0
        mandatory_missing = 0
        optional_verified = 0
        uploaded_count = 0
        verified_count = 0

        for req in reqs:
            matched_doc, effective_status = _select_best_matching_document(req, user_docs)
            is_uploaded = matched_doc is not None
            is_verified_valid = effective_status == DocumentStatusEnum.VERIFIED.value
            is_missing = not is_uploaded or effective_status in {
                DocumentStatusEnum.NOT_UPLOADED.value,
                DocumentStatusEnum.REJECTED.value,
                DocumentStatusEnum.EXPIRED.value,
                DocumentStatusEnum.NEEDS_REPLACEMENT.value,
            }

            rejection_reason = None
            if matched_doc and matched_doc.verifications:
                for v in matched_doc.verifications:
                    if v.rejection_reason:
                        rejection_reason = v.rejection_reason
                        break

            item = ChecklistItemResponse(
                requirement=SchemeDocumentRequirementResponse.model_validate(req),
                status=effective_status,
                is_satisfied=is_verified_valid,
                is_missing=is_missing,
                matched_document_id=matched_doc.id if matched_doc else None,
                matched_document_title=matched_doc.document_title if matched_doc else None,
                matched_document_expiry=(
                    matched_doc.expiry_date.isoformat()
                    if matched_doc and matched_doc.expiry_date
                    else None
                ),
                rejection_reason=rejection_reason,
            )

            if is_uploaded:
                uploaded_count += 1
            if is_verified_valid:
                verified_count += 1

            if req.is_mandatory:
                mandatory_items.append(item)
                if is_uploaded:
                    mandatory_uploaded += 1
                if is_verified_valid:
                    mandatory_verified += 1
                if is_missing:
                    mandatory_missing += 1
            else:
                optional_items.append(item)
                if is_verified_valid:
                    optional_verified += 1

        mandatory_total = len(mandatory_items)
        completion_pct = (
            round((mandatory_verified / mandatory_total) * 100)
            if mandatory_total > 0
            else 100
        )

        completion = SchemeDocumentCompletionResponse(
            scheme_id=scheme.id,
            scheme_name=scheme.scheme_name,
            mandatory_total=mandatory_total,
            mandatory_verified=mandatory_verified,
            mandatory_uploaded=mandatory_uploaded,
            mandatory_missing=mandatory_missing,
            optional_total=len(optional_items),
            optional_verified=optional_verified,
            uploaded_count=uploaded_count,
            verified_count=verified_count,
            completion_percentage=completion_pct,
        )

        return SchemeDocumentChecklistResponse(
            scheme_id=scheme.id,
            scheme_name=scheme.scheme_name,
            mandatory_documents=mandatory_items,
            optional_documents=optional_items,
            completion=completion,
        )

    def get_scheme_completion(
        self,
        *,
        user: User,
        scheme_id: UUID,
    ) -> SchemeDocumentCompletionResponse:
        return self.get_scheme_checklist(user=user, scheme_id=scheme_id).completion

    # ---- Admin Management ----

    def create_requirement(
        self,
        payload: SchemeDocumentRequirementCreateRequest,
    ) -> SchemeDocumentRequirementResponse:
        self._require_scheme(payload.scheme_id)
        req = SchemeDocumentRequirement(
            scheme_id=payload.scheme_id,
            document_type=payload.document_type.value,
            document_name=payload.document_name,
            description=payload.description,
            is_mandatory=payload.is_mandatory,
            accepted_formats=payload.accepted_formats,
            maximum_file_size=payload.maximum_file_size,
            validity_required=payload.validity_required,
            official_source_url=payload.official_source_url,
            last_verified_at=datetime.now(timezone.utc),
            instructions=payload.instructions,
        )
        saved = self.req_repo.create(req)
        return SchemeDocumentRequirementResponse.model_validate(saved)

    def update_requirement(
        self,
        requirement_id: UUID,
        payload: SchemeDocumentRequirementUpdateRequest,
    ) -> SchemeDocumentRequirementResponse:
        req = self.req_repo.get_by_id(requirement_id)
        if not req:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document requirement not found.",
            )
        fields_set = payload.model_fields_set
        for field_name in [
            "document_name",
            "description",
            "is_mandatory",
            "accepted_formats",
            "maximum_file_size",
            "validity_required",
            "official_source_url",
            "instructions",
        ]:
            if field_name in fields_set:
                setattr(req, field_name, getattr(payload, field_name))
        if "document_type" in fields_set and payload.document_type is not None:
            req.document_type = payload.document_type.value

        req.last_verified_at = datetime.now(timezone.utc)
        saved = self.req_repo.save(req)
        return SchemeDocumentRequirementResponse.model_validate(saved)

    def delete_requirement(self, requirement_id: UUID) -> None:
        req = self.req_repo.get_by_id(requirement_id)
        if not req:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document requirement not found.",
            )
        self.req_repo.delete(req)
