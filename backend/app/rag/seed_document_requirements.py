"""Seed verified scheme document requirements from official scheme catalog records."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.scheme_document_requirement import SchemeDocumentRequirement
from app.repositories.document_requirement_repository import DocumentRequirementRepository
from app.repositories.scheme_repository import SchemeRepository
from app.schemas.citizen_document import DocumentTypeEnum


def infer_document_type(doc_name: str) -> str:
    lower = doc_name.lower()
    if "aadhaar" in lower:
        return DocumentTypeEnum.AADHAAR_CARD.value
    if "income" in lower:
        return DocumentTypeEnum.INCOME_CERTIFICATE.value
    if "caste" in lower:
        return DocumentTypeEnum.CASTE_CERTIFICATE.value
    if "residence" in lower or "address" in lower or "domicile" in lower:
        return DocumentTypeEnum.RESIDENCE_CERTIFICATE.value
    if "ration" in lower:
        return DocumentTypeEnum.RATION_CARD.value
    if "land" in lower or "pattadar" in lower or "ror" in lower:
        return DocumentTypeEnum.LAND_OWNERSHIP_DOCUMENT.value
    if "bank" in lower or "passbook" in lower:
        return DocumentTypeEnum.BANK_PASSBOOK.value
    if "photo" in lower:
        return DocumentTypeEnum.PHOTOGRAPH.value
    if "marksheet" in lower or "bonafide" in lower or "study" in lower or "education" in lower:
        return DocumentTypeEnum.EDUCATIONAL_CERTIFICATE.value
    if "disability" in lower or "sadarem" in lower:
        return DocumentTypeEnum.DISABILITY_CERTIFICATE.value
    if "birth" in lower:
        return DocumentTypeEnum.BIRTH_CERTIFICATE.value
    return DocumentTypeEnum.OTHER.value


def infer_validity_required(doc_type: str) -> bool:
    return doc_type in {
        DocumentTypeEnum.INCOME_CERTIFICATE.value,
        DocumentTypeEnum.EDUCATIONAL_CERTIFICATE.value,
    }


def seed_verified_document_requirements(db: Session) -> int:
    """Populate scheme_document_requirements idempotently from verified scheme_documents."""
    scheme_repo = SchemeRepository(db)
    req_repo = DocumentRequirementRepository(db)
    schemes, _ = scheme_repo.list_schemes(active_only=True, limit=100)

    created_count = 0
    now = datetime.now(timezone.utc)

    for scheme_summary in schemes:
        scheme = scheme_repo.get_by_id(scheme_summary.id)
        if not scheme:
            continue

        existing = req_repo.list_by_scheme(scheme.id)
        existing_names = {r.document_name.lower() for r in existing}

        for doc in scheme.documents:
            if doc.document_name.lower() in existing_names:
                continue
            doc_type = infer_document_type(doc.document_name)
            validity_req = infer_validity_required(doc_type)
            req = SchemeDocumentRequirement(
                scheme_id=scheme.id,
                document_type=doc_type,
                document_name=doc.document_name,
                description=doc.description or f"Required for {scheme.scheme_name}",
                is_mandatory=doc.is_mandatory,
                accepted_formats=["pdf", "jpg", "jpeg", "png"],
                maximum_file_size=5 * 1024 * 1024,
                validity_required=validity_req,
                official_source_url=scheme.official_url,
                last_verified_at=scheme.last_verified_at or now,
                instructions=(
                    "Upload a clear, readable PDF or image scan (max 5 MB). "
                    + (
                        "Include issue and expiry dates if valid for the current financial/academic year."
                        if validity_req
                        else "Ensure all details are clearly visible."
                    )
                ),
            )
            db.add(req)
            created_count += 1

    db.commit()
    return created_count
