from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "Government Benefit Discovery Agent"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Security & JWT
    JWT_SECRET_KEY: str = "insecure-dev-only-change-before-production-64-chars-minimum-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REMEMBER_ME_EXPIRE_DAYS: int = 7
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = 30

    # Cookie & CSRF Settings
    COOKIE_NAME: str = "access_token"
    CSRF_COOKIE_NAME: str = "csrf_token"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"
    COOKIE_DOMAIN: str | None = None

    # Database
    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/gov_benefit_db"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    FRONTEND_URL: str = "http://localhost:5173"

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_LOGIN: str = "10/minute"
    RATE_LIMIT_REGISTER: str = "5/minute"
    RATE_LIMIT_FORGOT_PASSWORD: str = "5/minute"

    # Email Integration
    EMAIL_ENABLED: bool = False
    SMTP_HOST: str = "smtp.example.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@govbenefit.example.gov"
    SMTP_USE_TLS: bool = True

    # Module 3: LLM, Embeddings, ChromaDB & Agent Configuration
    LLM_PROVIDER: str = "gemini"
    LLM_MODEL: str = "gemini-2.5-flash"
    LLM_API_KEY: str = ""
    LLM_TIMEOUT_SECONDS: int = 30
    LLM_MAX_RETRIES: int = 2
    EMBEDDING_PROVIDER: str = "sentence_transformers"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    CHROMA_PERSIST_DIRECTORY: str = "./data/chroma"
    CHROMA_COLLECTION_NAME: str = "government_schemes"
    RAG_TOP_K: int = 6
    AGENT_RECURSION_LIMIT: int = 15
    AGENT_EXECUTION_TIMEOUT_SECONDS: int = 45
    APPROVED_SCHEME_DOMAINS: str = "myscheme.gov.in,india.gov.in,telangana.gov.in,gov.in,nic.in"

    # Module 5: Private Document Storage & Validation
    DOCUMENT_STORAGE_DIR: str = "./private_storage/documents"
    MAX_DOCUMENT_FILE_SIZE_BYTES: int = 5 * 1024 * 1024
    ALLOWED_DOCUMENT_EXTENSIONS: str = "pdf,jpg,jpeg,png"
    RATE_LIMIT_DOCUMENT_UPLOAD: str = "20/minute"

    # Module 6: OCR Document Processing & Information Extraction
    OCR_PRIMARY_ENGINE: str = "tesseract"
    TESSERACT_CMD: str = ""
    OCR_PDF_DPI: int = 200
    OCR_MIN_CONFIDENCE: float = 55.0
    OCR_MIN_PDF_TEXT_CHARS: int = 25
    OCR_MAX_PDF_PAGES: int = 10
    OCR_USE_LLM_EXTRACTION: bool = True
    RATE_LIMIT_OCR: str = "15/minute"

    # Module 9: Official Application Status Integration (Optional)
    OFFICIAL_STATUS_API_ENABLED: bool = False
    OFFICIAL_STATUS_API_BASE_URL: str = ""
    OFFICIAL_STATUS_API_KEY: str = ""
    OFFICIAL_STATUS_API_TIMEOUT_SECONDS: int = 10

    @property
    def allowed_document_extensions_list(self) -> List[str]:
        return [ext.strip().lower().lstrip(".") for ext in self.ALLOWED_DOCUMENT_EXTENSIONS.split(",") if ext.strip()]

    @property
    def approved_domains_list(self) -> List[str]:
        return [d.strip().lower() for d in self.APPROVED_SCHEME_DOMAINS.split(",") if d.strip()]

    @field_validator("COOKIE_DOMAIN", mode="before")
    @classmethod
    def empty_str_to_none(cls, value: str | None) -> str | None:
        if value is not None and value.strip() == "":
            return None
        return value

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
