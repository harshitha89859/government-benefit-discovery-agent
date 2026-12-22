import sys
from pathlib import Path
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import app.models.user  # noqa: F401
import app.models.citizen_profile  # noqa: F401
import app.models.family_detail  # noqa: F401
import app.models.scheme_category  # noqa: F401
import app.models.scheme  # noqa: F401
import app.models.scheme_document  # noqa: F401
import app.models.eligibility_rule  # noqa: F401
import app.models.eligibility_assessment  # noqa: F401
import app.models.eligibility_assessment_detail  # noqa: F401
import app.models.citizen_document  # noqa: F401
import app.models.scheme_document_requirement  # noqa: F401
import app.models.document_verification  # noqa: F401
import app.models.document_ocr_job  # noqa: F401
import app.models.document_extracted_data  # noqa: F401
import app.models.scheme_application_form  # noqa: F401
import app.models.scheme_application_form_field  # noqa: F401
import app.models.citizen_application  # noqa: F401
import app.models.application_tracking_record  # noqa: F401
import app.models.application_status_history  # noqa: F401
import app.models.application_notification  # noqa: F401
import app.models.application_submission  # noqa: F401
from app.api.dependencies import limiter
from app.database.base import Base
from app.database.session import get_db
from app.main import app as fastapi_app


SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


@pytest.fixture(autouse=True)
def reset_database() -> Generator[None, None, None]:
    """Create fresh database tables for each test case."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    limiter.enabled = False
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Provide an isolated SQLAlchemy session for direct DB assertions."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient wired to the isolated test database."""

    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    fastapi_app.dependency_overrides[get_db] = override_get_db
    with TestClient(fastapi_app) as test_client:
        yield test_client
    fastapi_app.dependency_overrides.clear()
