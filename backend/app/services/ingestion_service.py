import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.models.scheme_document import SchemeIngestionJob
from app.rag.ingestion import SchemeIngestionPipeline
from app.rag.vector_store import SchemeVectorStore
from app.repositories.discovery_repository import DiscoveryRepository
from app.repositories.scheme_repository import SchemeRepository
from app.schemas.scheme import IngestionJobResponse, SchemeIngestRequest

logger = logging.getLogger(__name__)


def run_ingestion_background(
    job_id: UUID,
    payload_dict: dict,
    *,
    db_session_factory=SessionLocal,
    vector_store: SchemeVectorStore | None = None,
) -> None:
    """Execute scheme ingestion in a background task with isolated DB session."""
    db: Session = db_session_factory()
    try:
        discovery_repo = DiscoveryRepository(db)
        scheme_repo = SchemeRepository(db)
        job = db.get(SchemeIngestionJob, job_id)
        if not job:
            return

        store = vector_store or SchemeVectorStore()
        pipeline = SchemeIngestionPipeline(scheme_repo, store)
        stats = pipeline.ingest(
            include_verified_catalog=bool(payload_dict.get("include_verified_catalog", True)),
            source_urls=list(payload_dict.get("source_urls") or []),
            force_reindex=bool(payload_dict.get("force_reindex", False)),
        )

        job.status = "completed"
        job.sources_processed = stats["sources_processed"]
        job.chunks_indexed = stats["chunks_indexed"]
        job.duplicates_skipped = stats["duplicates_skipped"]
        job.flagged_for_review = stats["flagged_for_review"]
        job.details = {"errors": stats["errors"]}
        job.completed_at = datetime.now(timezone.utc)
        discovery_repo.update_ingestion_job(job)
    except Exception as exc:
        logger.exception("Background scheme ingestion job %s failed", job_id)
        try:
            job = db.get(SchemeIngestionJob, job_id)
            if job:
                job.status = "failed"
                job.error_message = str(exc)
                job.completed_at = datetime.now(timezone.utc)
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


class IngestionService:
    """Service layer for managing administrator-triggered scheme ingestion."""

    def __init__(self, discovery_repo: DiscoveryRepository) -> None:
        self.discovery_repo = discovery_repo

    def start_ingestion_job(self, admin_user_id: UUID) -> IngestionJobResponse:
        job = self.discovery_repo.create_ingestion_job(triggered_by=admin_user_id)
        return IngestionJobResponse.model_validate(job)

    def get_latest_status(self) -> IngestionJobResponse | None:
        job = self.discovery_repo.get_latest_ingestion_job()
        if not job:
            return None
        return IngestionJobResponse.model_validate(job)
