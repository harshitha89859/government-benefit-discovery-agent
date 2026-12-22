"""CLI helper to ingest the verified official scheme catalog into PostgreSQL and ChromaDB."""

from app.database.session import SessionLocal
from app.rag.ingestion import SchemeIngestionPipeline
from app.rag.seed_application_forms import seed_verified_application_forms
from app.rag.seed_document_requirements import seed_verified_document_requirements
from app.rag.seed_eligibility_rules import seed_verified_eligibility_rules
from app.rag.vector_store import SchemeVectorStore
from app.repositories.scheme_repository import SchemeRepository


def main() -> None:
    db = SessionLocal()
    try:
        pipeline = SchemeIngestionPipeline(SchemeRepository(db), SchemeVectorStore())
        stats = pipeline.ingest(include_verified_catalog=True)
        rules_added = seed_verified_eligibility_rules(db)
        reqs_added = seed_verified_document_requirements(db)
        forms_added = seed_verified_application_forms(db)
        print(
            "Verified scheme catalog ingestion complete:",
            stats,
            "eligibility_rules_added:",
            rules_added,
            "document_requirements_added:",
            reqs_added,
            "application_forms_added:",
            forms_added,
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
