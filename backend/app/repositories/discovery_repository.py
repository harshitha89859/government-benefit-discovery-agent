from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.scheme import DiscoverySession
from app.models.scheme_document import SchemeIngestionJob


class DiscoveryRepository:
    """Database access layer for discovery sessions and ingestion job statuses."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_session(
        self,
        *,
        user_id: UUID,
        query_text: str | None,
        selected_categories: list[str],
        selected_state: str | None,
        intent_summary: dict,
        recommendations: list[dict],
        agent_trace: list[dict],
        status: str = "completed",
    ) -> DiscoverySession:
        session = DiscoverySession(
            user_id=user_id,
            query_text=query_text,
            selected_categories=selected_categories,
            selected_state=selected_state,
            intent_summary=intent_summary,
            recommendations=recommendations,
            agent_trace=agent_trace,
            status=status,
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_session_by_id_and_user(
        self,
        session_id: UUID,
        user_id: UUID,
    ) -> DiscoverySession | None:
        stmt = select(DiscoverySession).where(
            DiscoverySession.id == session_id,
            DiscoverySession.user_id == user_id,
        )
        return self.db.scalar(stmt)

    def create_ingestion_job(self, triggered_by: UUID | None) -> SchemeIngestionJob:
        job = SchemeIngestionJob(
            triggered_by=triggered_by,
            status="running",
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def update_ingestion_job(self, job: SchemeIngestionJob) -> SchemeIngestionJob:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_latest_ingestion_job(self) -> SchemeIngestionJob | None:
        stmt = (
            select(SchemeIngestionJob)
            .order_by(SchemeIngestionJob.started_at.desc())
            .limit(1)
        )
        return self.db.scalar(stmt)
