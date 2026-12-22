import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from app.rag.chunking import DocumentChunk, chunk_scheme_text
from app.rag.document_loader import (
    fetch_approved_source_document,
    load_schemes_from_json,
)
from app.rag.vector_store import SchemeVectorStore
from app.repositories.scheme_repository import SchemeRepository

logger = logging.getLogger(__name__)

SEED_FILE_PATH = Path(__file__).resolve().parent / "verified_schemes_seed.json"
STALE_VERIFICATION_DAYS = 180


def _parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    normalized = value.replace("Z", "+00:00")
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def evaluate_verification_status(scheme_data: dict[str, Any]) -> str:
    """Flag incomplete or outdated scheme records for administrator review."""
    explicit_status = str(scheme_data.get("verification_status", "verified")).strip().lower()
    required_fields = ["scheme_name", "official_url", "source_url", "benefits", "eligibility_summary"]
    if any(not str(scheme_data.get(field) or "").strip() for field in required_fields):
        return "needs_review"

    verified_at = _parse_iso_datetime(scheme_data.get("last_verified_at"))
    if verified_at is None or (datetime.now(timezone.utc) - verified_at) > timedelta(days=STALE_VERIFICATION_DAYS):
        return "needs_review"

    return explicit_status if explicit_status in {"verified", "needs_review", "outdated"} else "needs_review"


def build_scheme_document_text(scheme_data: dict[str, Any]) -> str:
    """Combine structured scheme facts into coherent sections for RAG indexing."""
    lines = [
        f"Description: {scheme_data.get('description', '')}",
        f"Target Beneficiaries: {scheme_data.get('target_beneficiaries', '')}",
        f"Benefits: {scheme_data.get('benefits', '')}",
        f"Eligibility Summary: {scheme_data.get('eligibility_summary', '')}",
    ]
    for label, key in [
        ("Income Conditions", "income_conditions"),
        ("Age Conditions", "age_conditions"),
        ("Education Conditions", "education_conditions"),
        ("Occupation Conditions", "occupation_conditions"),
    ]:
        if scheme_data.get(key):
            lines.append(f"{label}: {scheme_data[key]}")

    docs = scheme_data.get("required_documents") or []
    if docs:
        doc_names = ", ".join(d.get("document_name", "") for d in docs if d.get("document_name"))
        lines.append(f"Required Documents: {doc_names}")

    lines.append(f"Application Procedure: {scheme_data.get('application_procedure', '')}")
    lines.append(f"Official Website: {scheme_data.get('official_url', '')}")
    return "\n".join(lines)


class SchemeIngestionPipeline:
    """Orchestrates verified scheme ingestion, chunking, deduplication, and vector indexing."""

    def __init__(
        self,
        scheme_repo: SchemeRepository,
        vector_store: SchemeVectorStore,
    ) -> None:
        self.scheme_repo = scheme_repo
        self.vector_store = vector_store

    def ingest(
        self,
        *,
        include_verified_catalog: bool = True,
        source_urls: list[str] | None = None,
        force_reindex: bool = False,
    ) -> dict[str, Any]:
        stats = {
            "sources_processed": 0,
            "chunks_indexed": 0,
            "duplicates_skipped": 0,
            "flagged_for_review": 0,
            "errors": [],
        }

        all_chunks: list[DocumentChunk] = []

        if include_verified_catalog and SEED_FILE_PATH.exists():
            seed_items = load_schemes_from_json(SEED_FILE_PATH.read_text(encoding="utf-8"))
            for item in seed_items:
                stats["sources_processed"] += 1
                status = evaluate_verification_status(item)
                if status != "verified":
                    stats["flagged_for_review"] += 1

                last_verified = _parse_iso_datetime(item.get("last_verified_at"))
                scheme = self.scheme_repo.upsert_scheme_record(
                    scheme_code=item.get("scheme_code"),
                    scheme_name=item["scheme_name"],
                    description=item["description"],
                    department=item["department"],
                    scheme_level=item["scheme_level"],
                    applicable_state=item.get("applicable_state"),
                    category=item["category"],
                    target_beneficiaries=item["target_beneficiaries"],
                    benefits=item["benefits"],
                    eligibility_summary=item["eligibility_summary"],
                    income_conditions=item.get("income_conditions"),
                    age_conditions=item.get("age_conditions"),
                    education_conditions=item.get("education_conditions"),
                    occupation_conditions=item.get("occupation_conditions"),
                    application_procedure=item["application_procedure"],
                    official_url=item["official_url"],
                    source_url=item["source_url"],
                    verification_status=status,
                    last_verified_at=last_verified,
                    required_documents=item.get("required_documents") or [],
                )

                chunks = chunk_scheme_text(
                    scheme_id=str(scheme.id),
                    scheme_name=scheme.scheme_name,
                    scheme_level=scheme.scheme_level,
                    applicable_state=scheme.applicable_state,
                    category=scheme.category,
                    department=scheme.department,
                    source_url=scheme.source_url,
                    official_url=scheme.official_url,
                    verification_status=scheme.verification_status,
                    last_verified_iso=last_verified.isoformat() if last_verified else None,
                    document_title=f"{scheme.scheme_name} Official Summary",
                    sections_text=build_scheme_document_text(item),
                )

                for chunk in chunks:
                    if not force_reindex and self.scheme_repo.has_embedding_hash(chunk.content_hash):
                        stats["duplicates_skipped"] += 1
                        continue
                    self.scheme_repo.upsert_embedding_metadata(
                        scheme_id=scheme.id,
                        chroma_collection=self.vector_store.collection_name,
                        chroma_document_id=chunk.chunk_id,
                        chunk_index=chunk.chunk_index,
                        content_hash=chunk.content_hash,
                        source_url=scheme.source_url,
                        document_title=chunk.metadata["document_title"],
                        verification_status=scheme.verification_status,
                        last_verified_at=last_verified,
                    )
                    all_chunks.append(chunk)

        for url in source_urls or []:
            try:
                extracted = fetch_approved_source_document(url)
                stats["sources_processed"] += 1
                if not force_reindex and self.scheme_repo.has_embedding_hash(extracted.content_hash):
                    stats["duplicates_skipped"] += 1
                    continue

                now = datetime.now(timezone.utc)
                scheme = self.scheme_repo.upsert_scheme_record(
                    scheme_code=None,
                    scheme_name=extracted.title,
                    description=extracted.content[:1500] or "Extracted from approved official source.",
                    department="Official Government Department (Pending Review)",
                    scheme_level="central",
                    applicable_state=None,
                    category="Social Welfare",
                    target_beneficiaries="Refer to official source document.",
                    benefits="Refer to official source document.",
                    eligibility_summary="Extracted from official source; administrator verification required.",
                    income_conditions=None,
                    age_conditions=None,
                    education_conditions=None,
                    occupation_conditions=None,
                    application_procedure="Refer to official portal URL.",
                    official_url=url,
                    source_url=url,
                    verification_status="needs_review",
                    last_verified_at=now,
                    required_documents=[],
                )
                stats["flagged_for_review"] += 1

                chunks = chunk_scheme_text(
                    scheme_id=str(scheme.id),
                    scheme_name=scheme.scheme_name,
                    scheme_level=scheme.scheme_level,
                    applicable_state=scheme.applicable_state,
                    category=scheme.category,
                    department=scheme.department,
                    source_url=url,
                    official_url=url,
                    verification_status="needs_review",
                    last_verified_iso=now.isoformat(),
                    document_title=extracted.title,
                    sections_text=extracted.content,
                )
                for chunk in chunks:
                    self.scheme_repo.upsert_embedding_metadata(
                        scheme_id=scheme.id,
                        chroma_collection=self.vector_store.collection_name,
                        chroma_document_id=chunk.chunk_id,
                        chunk_index=chunk.chunk_index,
                        content_hash=chunk.content_hash,
                        source_url=url,
                        document_title=extracted.title,
                        verification_status="needs_review",
                        last_verified_at=now,
                    )
                    all_chunks.append(chunk)
            except Exception as exc:
                logger.warning("Failed ingesting source URL %s: %s", url, exc)
                stats["errors"].append({"url": url, "reason": str(exc)})

        self.scheme_repo.db.commit()

        if all_chunks:
            stats["chunks_indexed"] = self.vector_store.upsert_chunks(all_chunks)

        return stats
