from fastapi import APIRouter

from app.api.v1.admin_eligibility_rules import router as admin_eligibility_rules_router
from app.api.v1.admin_management import router as admin_management_router
from app.api.v1.admin_tracking import router as admin_tracking_router
from app.api.v1.applications import router as applications_router
from app.api.v1.auth import router as auth_router
from app.api.v1.discovery import router as discovery_router
from app.api.v1.document_requirements import admin_router as admin_doc_requirements_router
from app.api.v1.document_requirements import router as doc_requirements_router
from app.api.v1.document_verification import router as doc_verification_router
from app.api.v1.documents import router as documents_router
from app.api.v1.eligibility import router as eligibility_router
from app.api.v1.family import router as family_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.ocr import router as ocr_router
from app.api.v1.profiles import router as profiles_router
from app.api.v1.schemes import admin_router as schemes_admin_router
from app.api.v1.schemes import router as schemes_router
from app.api.v1.submission import router as submission_router
from app.api.v1.tracking import router as tracking_router
from app.api.v1.users import router as users_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(profiles_router)
api_router.include_router(family_router)
api_router.include_router(schemes_router)
api_router.include_router(schemes_admin_router)
api_router.include_router(discovery_router)
api_router.include_router(eligibility_router)
api_router.include_router(admin_eligibility_rules_router)
api_router.include_router(documents_router)
api_router.include_router(doc_requirements_router)
api_router.include_router(admin_doc_requirements_router)
api_router.include_router(doc_verification_router)
api_router.include_router(ocr_router)
api_router.include_router(applications_router)
api_router.include_router(submission_router)
api_router.include_router(tracking_router)
api_router.include_router(notifications_router)
api_router.include_router(admin_tracking_router)
api_router.include_router(admin_management_router)

# Future module router (Module 10) will be registered here:
