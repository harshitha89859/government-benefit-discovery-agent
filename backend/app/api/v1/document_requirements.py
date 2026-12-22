from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_admin_user
from app.database.session import get_db
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.repositories.document_requirement_repository import DocumentRequirementRepository
from app.repositories.scheme_repository import SchemeRepository
from app.schemas.auth import MessageResponse
from app.schemas.scheme_document_requirement import (
    SchemeDocumentChecklistResponse,
    SchemeDocumentCompletionResponse,
    SchemeDocumentRequirementCreateRequest,
    SchemeDocumentRequirementResponse,
    SchemeDocumentRequirementUpdateRequest,
)
from app.services.document_requirement_service import DocumentRequirementService

router = APIRouter(prefix="/schemes", tags=["Scheme Document Requirements"])
admin_router = APIRouter(prefix="/admin/document-requirements", tags=["Admin Document Requirements"])


def _get_requirement_service(db: Session = Depends(get_db)) -> DocumentRequirementService:
    return DocumentRequirementService(
        scheme_repo=SchemeRepository(db),
        req_repo=DocumentRequirementRepository(db),
        doc_repo=DocumentRepository(db),
    )


@router.get(
    "/{scheme_id}/documents",
    response_model=list[SchemeDocumentRequirementResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve required and optional documents for a scheme",
)
def get_scheme_document_requirements(
    scheme_id: UUID,
    current_user: User = Depends(get_current_user),
    service: DocumentRequirementService = Depends(_get_requirement_service),
) -> list[SchemeDocumentRequirementResponse]:
    """List verified document requirements configured for a government scheme."""
    return service.list_scheme_requirements(scheme_id)


@router.get(
    "/{scheme_id}/documents/checklist",
    response_model=SchemeDocumentChecklistResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve personalized document checklist for a scheme",
)
def get_scheme_document_checklist(
    scheme_id: UUID,
    current_user: User = Depends(get_current_user),
    service: DocumentRequirementService = Depends(_get_requirement_service),
) -> SchemeDocumentChecklistResponse:
    """Compare scheme requirements against the authenticated citizen's documents."""
    return service.get_scheme_checklist(user=current_user, scheme_id=scheme_id)


@router.get(
    "/{scheme_id}/documents/completion",
    response_model=SchemeDocumentCompletionResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve document checklist completion percentage for a scheme",
)
def get_scheme_document_completion(
    scheme_id: UUID,
    current_user: User = Depends(get_current_user),
    service: DocumentRequirementService = Depends(_get_requirement_service),
) -> SchemeDocumentCompletionResponse:
    """Return mandatory/optional document counts and completion progress."""
    return service.get_scheme_completion(user=current_user, scheme_id=scheme_id)


@admin_router.post(
    "/",
    response_model=SchemeDocumentRequirementResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a scheme document requirement (Admin only)",
)
def create_document_requirement(
    payload: SchemeDocumentRequirementCreateRequest,
    admin_user: User = Depends(require_admin_user),
    service: DocumentRequirementService = Depends(_get_requirement_service),
) -> SchemeDocumentRequirementResponse:
    return service.create_requirement(payload)


@admin_router.put(
    "/{requirement_id}",
    response_model=SchemeDocumentRequirementResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a scheme document requirement (Admin only)",
)
def update_document_requirement(
    requirement_id: UUID,
    payload: SchemeDocumentRequirementUpdateRequest,
    admin_user: User = Depends(require_admin_user),
    service: DocumentRequirementService = Depends(_get_requirement_service),
) -> SchemeDocumentRequirementResponse:
    return service.update_requirement(requirement_id, payload)


@admin_router.delete(
    "/{requirement_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a scheme document requirement (Admin only)",
)
def delete_document_requirement(
    requirement_id: UUID,
    admin_user: User = Depends(require_admin_user),
    service: DocumentRequirementService = Depends(_get_requirement_service),
) -> MessageResponse:
    service.delete_requirement(requirement_id)
    return MessageResponse(message="Document requirement deleted successfully.")
