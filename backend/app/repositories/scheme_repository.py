from datetime import datetime
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.scheme import Scheme, SchemeEmbeddingMetadata
from app.models.scheme_category import SchemeCategory
from app.models.scheme_document import SchemeDocument


class SchemeRepository:
    """Database access layer for verified schemes, categories, documents, and vector metadata."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_categories(self) -> list[SchemeCategory]:
        stmt = select(SchemeCategory).order_by(SchemeCategory.category_name.asc())
        return list(self.db.scalars(stmt).all())

    def get_or_create_category(
        self,
        category_name: str,
        description: str | None = None,
    ) -> SchemeCategory:
        cleaned = category_name.strip()
        stmt = select(SchemeCategory).where(
            func.lower(SchemeCategory.category_name) == cleaned.lower()
        )
        existing = self.db.scalar(stmt)
        if existing:
            return existing

        cat = SchemeCategory(
            category_name=cleaned,
            description=description or f"Government welfare schemes in {cleaned}.",
        )
        self.db.add(cat)
        self.db.flush()
        return cat

    def list_schemes(
        self,
        *,
        category: str | None = None,
        state: str | None = None,
        scheme_level: str | None = None,
        search: str | None = None,
        active_only: bool = True,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Scheme], int]:
        stmt = select(Scheme)
        count_stmt = select(func.count(Scheme.id))

        filters = []
        if active_only:
            filters.append(Scheme.is_active.is_(True))
        if category:
            filters.append(func.lower(Scheme.category) == category.strip().lower())
        if scheme_level:
            filters.append(func.lower(Scheme.scheme_level) == scheme_level.strip().lower())
        if state:
            state_clean = state.strip().lower()
            filters.append(
                or_(
                    Scheme.applicable_state.is_(None),
                    func.lower(Scheme.applicable_state) == state_clean,
                )
            )
        if search:
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    Scheme.scheme_name.ilike(term),
                    Scheme.description.ilike(term),
                    Scheme.benefits.ilike(term),
                    Scheme.eligibility_summary.ilike(term),
                    Scheme.category.ilike(term),
                )
            )

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(self.db.scalar(count_stmt) or 0)
        stmt = stmt.order_by(Scheme.scheme_name.asc()).offset(offset).limit(limit)
        items = list(self.db.scalars(stmt).all())
        return items, total

    def get_by_id(self, scheme_id: UUID) -> Scheme | None:
        stmt = (
            select(Scheme)
            .options(joinedload(Scheme.documents))
            .where(Scheme.id == scheme_id)
        )
        return self.db.scalar(stmt)

    def get_by_ids(self, scheme_ids: list[UUID]) -> list[Scheme]:
        if not scheme_ids:
            return []
        stmt = (
            select(Scheme)
            .options(joinedload(Scheme.documents))
            .where(Scheme.id.in_(scheme_ids), Scheme.is_active.is_(True))
        )
        return list(self.db.scalars(stmt).unique().all())

    def get_by_code(self, scheme_code: str) -> Scheme | None:
        stmt = (
            select(Scheme)
            .options(joinedload(Scheme.documents))
            .where(Scheme.scheme_code == scheme_code)
        )
        return self.db.scalar(stmt)

    def get_by_source_url(self, source_url: str) -> Scheme | None:
        stmt = select(Scheme).where(Scheme.source_url == source_url)
        return self.db.scalar(stmt)

    def upsert_scheme_record(
        self,
        *,
        scheme_code: str | None,
        scheme_name: str,
        description: str,
        department: str,
        scheme_level: str,
        applicable_state: str | None,
        category: str,
        target_beneficiaries: str,
        benefits: str,
        eligibility_summary: str,
        income_conditions: str | None,
        age_conditions: str | None,
        education_conditions: str | None,
        occupation_conditions: str | None,
        application_procedure: str,
        official_url: str,
        source_url: str,
        verification_status: str,
        last_verified_at: datetime | None,
        required_documents: list[dict],
    ) -> Scheme:
        cat_obj = self.get_or_create_category(category)
        existing = self.get_by_code(scheme_code) if scheme_code else None
        if existing is None:
            existing = self.get_by_source_url(source_url)

        if existing:
            scheme = existing
        else:
            scheme = Scheme(scheme_code=scheme_code)
            self.db.add(scheme)

        scheme.scheme_name = scheme_name
        scheme.description = description
        scheme.department = department
        scheme.scheme_level = scheme_level
        scheme.applicable_state = applicable_state
        scheme.category_id = cat_obj.id
        scheme.category = cat_obj.category_name
        scheme.target_beneficiaries = target_beneficiaries
        scheme.benefits = benefits
        scheme.eligibility_summary = eligibility_summary
        scheme.income_conditions = income_conditions
        scheme.age_conditions = age_conditions
        scheme.education_conditions = education_conditions
        scheme.occupation_conditions = occupation_conditions
        scheme.application_procedure = application_procedure
        scheme.official_url = official_url
        scheme.source_url = source_url
        scheme.verification_status = verification_status
        scheme.last_verified_at = last_verified_at
        scheme.is_active = True

        self.db.flush()

        # Refresh required documents declaratively
        existing_docs = {d.document_name.lower(): d for d in scheme.documents}
        for doc_data in required_documents:
            doc_name = str(doc_data.get("document_name", "")).strip()
            if not doc_name:
                continue
            doc_obj = existing_docs.get(doc_name.lower())
            if doc_obj is None:
                doc_obj = SchemeDocument(
                    scheme_id=scheme.id,
                    document_name=doc_name,
                    description=doc_data.get("description"),
                    is_mandatory=bool(doc_data.get("is_mandatory", True)),
                    document_type=doc_data.get("document_type", "required_document"),
                    source_url=doc_data.get("source_url") or source_url,
                    content_hash=doc_data.get("content_hash"),
                )
                self.db.add(doc_obj)
            else:
                doc_obj.description = doc_data.get("description")
                doc_obj.is_mandatory = bool(doc_data.get("is_mandatory", True))

        self.db.flush()
        return scheme

    def has_embedding_hash(self, content_hash: str) -> bool:
        stmt = select(SchemeEmbeddingMetadata.id).where(
            SchemeEmbeddingMetadata.content_hash == content_hash
        )
        return self.db.scalar(stmt) is not None

    def upsert_embedding_metadata(
        self,
        *,
        scheme_id: UUID,
        chroma_collection: str,
        chroma_document_id: str,
        chunk_index: int,
        content_hash: str,
        source_url: str,
        document_title: str,
        verification_status: str,
        last_verified_at: datetime | None,
        document_id: UUID | None = None,
    ) -> SchemeEmbeddingMetadata:
        stmt = select(SchemeEmbeddingMetadata).where(
            SchemeEmbeddingMetadata.chroma_document_id == chroma_document_id
        )
        record = self.db.scalar(stmt)
        if record is None:
            record = SchemeEmbeddingMetadata(
                scheme_id=scheme_id,
                chroma_collection=chroma_collection,
                chroma_document_id=chroma_document_id,
            )
            self.db.add(record)

        record.document_id = document_id
        record.chunk_index = chunk_index
        record.content_hash = content_hash
        record.source_url = source_url
        record.document_title = document_title
        record.verification_status = verification_status
        record.last_verified_at = last_verified_at
        self.db.flush()
        return record
