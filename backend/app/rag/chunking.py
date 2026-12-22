from dataclasses import dataclass
from typing import Any

from app.rag.document_loader import compute_content_hash
from app.rag.text_cleaner import clean_extracted_text


@dataclass
class DocumentChunk:
    """Coherent scheme text chunk preserving scheme and verification metadata."""

    chunk_id: str
    scheme_id: str
    chunk_index: int
    text: str
    content_hash: str
    metadata: dict[str, Any]


def chunk_scheme_text(
    *,
    scheme_id: str,
    scheme_name: str,
    scheme_level: str,
    applicable_state: str | None,
    category: str,
    department: str,
    source_url: str,
    official_url: str,
    verification_status: str,
    last_verified_iso: str | None,
    document_title: str,
    sections_text: str,
    document_id: str | None = None,
    max_chunk_chars: int = 900,
    overlap_chars: int = 120,
) -> list[DocumentChunk]:
    """
    Split scheme text into overlapping chunks while prefixing every chunk with
    scheme identity so eligibility conditions stay bound to their parent scheme.
    """
    cleaned = clean_extracted_text(sections_text)
    if not cleaned:
        return []

    state_label = applicable_state or "All India"
    header = (
        f"Scheme: {scheme_name} | Department: {department} | "
        f"Level: {scheme_level} | State: {state_label} | Category: {category}\n"
    )

    body_limit = max(250, max_chunk_chars - len(header))
    paragraphs = cleaned.split("\n")

    raw_windows: list[str] = []
    current_buf = ""

    for para in paragraphs:
        if len(para) > body_limit:
            if current_buf:
                raw_windows.append(current_buf.strip())
                current_buf = ""
            start = 0
            while start < len(para):
                end = start + body_limit
                raw_windows.append(para[start:end].strip())
                if end >= len(para):
                    break
                start = max(0, end - overlap_chars)
            continue

        candidate = f"{current_buf}\n{para}".strip() if current_buf else para
        if len(candidate) <= body_limit:
            current_buf = candidate
        else:
            raw_windows.append(current_buf.strip())
            tail = current_buf[-overlap_chars:] if overlap_chars > 0 else ""
            current_buf = f"{tail}\n{para}".strip() if tail else para

    if current_buf.strip():
        raw_windows.append(current_buf.strip())

    chunks: list[DocumentChunk] = []
    for idx, window in enumerate(raw_windows):
        full_text = f"{header}{window}".strip()
        chunk_hash = compute_content_hash(full_text)
        doc_key = document_id or "scheme"
        chunk_id = f"{scheme_id}:{doc_key}:{idx}"
        metadata: dict[str, Any] = {
            "scheme_id": scheme_id,
            "scheme_name": scheme_name,
            "scheme_level": scheme_level,
            "applicable_state": state_label,
            "category": category,
            "department": department,
            "source_url": source_url,
            "official_url": official_url,
            "verification_status": verification_status,
            "last_verified_at": last_verified_iso or "",
            "document_title": document_title,
            "document_id": document_id or "",
            "chunk_index": idx,
            "content_hash": chunk_hash,
        }
        chunks.append(
            DocumentChunk(
                chunk_id=chunk_id,
                scheme_id=scheme_id,
                chunk_index=idx,
                text=full_text,
                content_hash=chunk_hash,
                metadata=metadata,
            )
        )

    return chunks
