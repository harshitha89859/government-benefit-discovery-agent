import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.middleware import SlowAPIMiddleware

from app.api.dependencies import limiter
from app.api.router import api_router
from app.core.config import get_settings
from app.middleware.error_handler import register_exception_handlers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def create_application() -> FastAPI:
    """Application factory configured for modular expansion across Modules 1-10."""
    settings = get_settings()

    application = FastAPI(
        title=settings.APP_NAME,
        description=(
            "Backend API for the Government Benefit Discovery and Application Assistant. "
            "Module 1 provides citizen registration, authentication, session management, "
            "password recovery, and extensible user profile foundations."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    application.state.limiter = limiter
    application.add_middleware(SlowAPIMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
    )

    register_exception_handlers(application)
    application.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @application.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {"status": "healthy", "service": settings.APP_NAME}

    return application


app = create_application()
