from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_admin_user
from app.database.session import get_db
from app.models.user import User
from app.repositories.discovery_repository import DiscoveryRepository
from app.repositories.scheme_repository import SchemeRepository
from app.schemas.scheme import (
    EligibleSchemesResponse,
    IngestionJobResponse,
    SchemeCategoryResponse,
    SchemeDetailResponse,
    SchemeIngestRequest,
    SchemeListResponse,
)
from app.services.ingestion_service import IngestionService, run_ingestion_background
from app.services.scheme_service import SchemeService

router = APIRouter(prefix="/schemes", tags=["Government Schemes"])
admin_router = APIRouter(prefix="/admin/schemes", tags=["Admin Scheme Ingestion"])


def _get_scheme_service(db: Session = Depends(get_db)) -> SchemeService:
    return SchemeService(SchemeRepository(db))


def _get_ingestion_service(db: Session = Depends(get_db)) -> IngestionService:
    return IngestionService(DiscoveryRepository(db))


@router.get(
    "",
    response_model=SchemeListResponse,
    status_code=status.HTTP_200_OK,
    summary="List available verified government schemes",
)
def list_schemes(
    category: str | None = Query(default=None, max_length=120),
    state: str | None = Query(default=None, max_length=100),
    scheme_level: str | None = Query(default=None, max_length=32),
    search: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    scheme_service: SchemeService = Depends(_get_scheme_service),
) -> SchemeListResponse:
    """Retrieve verified government schemes with optional filters."""
    return scheme_service.list_schemes(
        category=category,
        state=state,
        scheme_level=scheme_level,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/categories",
    response_model=list[SchemeCategoryResponse],
    status_code=status.HTTP_200_OK,
    summary="List scheme categories",
)
def list_scheme_categories(
    current_user: User = Depends(get_current_user),
    scheme_service: SchemeService = Depends(_get_scheme_service),
) -> list[SchemeCategoryResponse]:
    """Retrieve available government scheme categories."""
    return scheme_service.list_categories()


@router.get(
    "/eligible",
    response_model=EligibleSchemesResponse,
    status_code=status.HTTP_200_OK,
    summary="List eligible government schemes matching the citizen's occupation role",
)
def list_eligible_schemes(
    occupation_category: str | None = Query(default=None, max_length=60),
    category: str | None = Query(default=None, max_length=120),
    state: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    scheme_service: SchemeService = Depends(_get_scheme_service),
) -> EligibleSchemesResponse:
    """Return active schemes eligible for the citizen's occupation role and profile."""
    return scheme_service.list_eligible_schemes_by_occupation(
        db=db,
        user=current_user,
        occupation_category=occupation_category,
        state=state,
        category=category,
    )


@router.get(
    "/{scheme_id}",
    response_model=SchemeDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get full scheme details and required documents",
)
def get_scheme_details(
    scheme_id: UUID,
    current_user: User = Depends(get_current_user),
    scheme_service: SchemeService = Depends(_get_scheme_service),
) -> SchemeDetailResponse:
    """Retrieve complete details for a single government scheme."""
    return scheme_service.get_scheme_details(scheme_id)


@admin_router.post(
    "/ingest",
    response_model=IngestionJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger background official scheme ingestion (Admin only)",
)
def trigger_scheme_ingestion(
    payload: SchemeIngestRequest,
    background_tasks: BackgroundTasks,
    admin_user: User = Depends(require_admin_user),
    ingestion_service: IngestionService = Depends(_get_ingestion_service),
) -> IngestionJobResponse:
    """Schedule background ingestion and vector indexing of approved scheme sources."""
    job = ingestion_service.start_ingestion_job(admin_user.id)
    background_tasks.add_task(
        run_ingestion_background,
        job.id,
        payload.model_dump(),
    )
    return job


@admin_router.get(
    "/ingestion-status",
    response_model=IngestionJobResponse | None,
    status_code=status.HTTP_200_OK,
    summary="Retrieve latest scheme ingestion job status (Admin only)",
)
def get_ingestion_status(
    admin_user: User = Depends(require_admin_user),
    ingestion_service: IngestionService = Depends(_get_ingestion_service),
) -> IngestionJobResponse | None:
    """Return the most recent background ingestion job status."""
    return ingestion_service.get_latest_status()
