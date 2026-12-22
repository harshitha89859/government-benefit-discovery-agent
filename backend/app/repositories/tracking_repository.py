from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.models.application_status_history import ApplicationStatusHistory
from app.models.application_tracking_record import ApplicationTrackingRecord
from app.models.citizen_application import CitizenApplication
from app.schemas.tracking import ACTIVE_TRACKING_STATUSES


class TrackingRepository:
    """PostgreSQL/SQLAlchemy repository for application tracking records and status history."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_tracking(self, record: ApplicationTrackingRecord) -> ApplicationTrackingRecord:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return self.get_by_application_and_user(record.application_id, record.citizen_id) or record

    def save_tracking(self, record: ApplicationTrackingRecord) -> ApplicationTrackingRecord:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return self.get_by_application_and_user(record.application_id, record.citizen_id) or record

    def add_history(self, entry: ApplicationStatusHistory) -> ApplicationStatusHistory:
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def get_by_application_and_user(
        self,
        application_id: UUID,
        citizen_id: UUID,
    ) -> ApplicationTrackingRecord | None:
        return (
            self.db.query(ApplicationTrackingRecord)
            .options(
                joinedload(ApplicationTrackingRecord.application).joinedload(CitizenApplication.scheme),
                joinedload(ApplicationTrackingRecord.citizen),
            )
            .filter(
                ApplicationTrackingRecord.application_id == application_id,
                ApplicationTrackingRecord.citizen_id == citizen_id,
            )
            .first()
        )

    def get_by_application_admin(self, application_id: UUID) -> ApplicationTrackingRecord | None:
        return (
            self.db.query(ApplicationTrackingRecord)
            .options(
                joinedload(ApplicationTrackingRecord.application).joinedload(CitizenApplication.scheme),
                joinedload(ApplicationTrackingRecord.citizen),
            )
            .filter(ApplicationTrackingRecord.application_id == application_id)
            .first()
        )

    def list_by_user(
        self,
        citizen_id: UUID,
        *,
        status_filter: str | None = None,
        search: str | None = None,
    ) -> list[ApplicationTrackingRecord]:
        query = (
            self.db.query(ApplicationTrackingRecord)
            .options(
                joinedload(ApplicationTrackingRecord.application).joinedload(CitizenApplication.scheme),
                joinedload(ApplicationTrackingRecord.citizen),
            )
            .filter(ApplicationTrackingRecord.citizen_id == citizen_id)
        )

        if status_filter and status_filter.upper() != "ALL":
            normalized = status_filter.upper().strip()
            if normalized == "ACTIVE":
                query = query.filter(ApplicationTrackingRecord.current_status.in_(ACTIVE_TRACKING_STATUSES))
            else:
                query = query.filter(ApplicationTrackingRecord.current_status == normalized)

        rows = query.order_by(ApplicationTrackingRecord.updated_at.desc()).all()

        if search and search.strip():
            term = search.strip().lower()
            rows = [
                r
                for r in rows
                if (r.tracking_reference and term in r.tracking_reference.lower())
                or (
                    r.application
                    and r.application.scheme
                    and term in r.application.scheme.scheme_name.lower()
                )
            ]
        return rows

    def list_all_admin(
        self,
        *,
        status_filter: str | None = None,
        search: str | None = None,
    ) -> list[ApplicationTrackingRecord]:
        query = self.db.query(ApplicationTrackingRecord).options(
            joinedload(ApplicationTrackingRecord.application).joinedload(CitizenApplication.scheme),
            joinedload(ApplicationTrackingRecord.citizen),
        )
        if status_filter and status_filter.upper() != "ALL":
            query = query.filter(ApplicationTrackingRecord.current_status == status_filter.upper().strip())
        rows = query.order_by(ApplicationTrackingRecord.updated_at.desc()).all()
        if search and search.strip():
            term = search.strip().lower()
            rows = [
                r
                for r in rows
                if (r.tracking_reference and term in r.tracking_reference.lower())
                or (
                    r.application
                    and r.application.scheme
                    and term in r.application.scheme.scheme_name.lower()
                )
                or (r.citizen and term in r.citizen.full_name.lower())
            ]
        return rows

    def list_history_by_application(self, application_id: UUID) -> list[ApplicationStatusHistory]:
        return (
            self.db.query(ApplicationStatusHistory)
            .filter(ApplicationStatusHistory.application_id == application_id)
            .order_by(ApplicationStatusHistory.updated_at.asc(), ApplicationStatusHistory.created_at.asc())
            .all()
        )
