from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.permissions import UserRole
from app.models.user import User
from app.rag.embeddings import EmbeddingService
from app.rag.ingestion import SchemeIngestionPipeline
from app.rag.vector_store import SchemeVectorStore
from app.repositories.scheme_repository import SchemeRepository
from tests.test_profiles import create_logged_in_user


def seed_schemes_for_tests(db_session):
    emb = EmbeddingService(settings=Settings(EMBEDDING_PROVIDER="local_hash"))
    store = SchemeVectorStore(embedding_service=emb, ephemeral=True)
    pipeline = SchemeIngestionPipeline(SchemeRepository(db_session), store)
    pipeline.ingest(include_verified_catalog=True)
    return store


def test_scheme_endpoints_require_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/schemes").status_code == 401
    assert client.get("/api/v1/schemes/categories").status_code == 401


def test_list_schemes_categories_and_scheme_details(client: TestClient, db_session) -> None:
    seed_schemes_for_tests(db_session)
    create_logged_in_user(client)

    cat_resp = client.get("/api/v1/schemes/categories")
    assert cat_resp.status_code == 200
    cat_names = [c["category_name"] for c in cat_resp.json()]
    assert "Education" in cat_names
    assert "Agriculture" in cat_names

    list_resp = client.get("/api/v1/schemes", params={"state": "Telangana", "category": "Education"})
    assert list_resp.status_code == 200
    items = list_resp.json()["items"]
    assert len(items) >= 1
    assert any("Telangana ePASS" in s["scheme_name"] for s in items)

    scheme_id = items[0]["id"]
    detail_resp = client.get(f"/api/v1/schemes/{scheme_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["id"] == scheme_id
    assert isinstance(detail["documents"], list)
    assert detail["official_url"].startswith("https://")


def test_admin_only_ingestion_access_control(client: TestClient, db_session) -> None:
    headers = create_logged_in_user(client, email="regular.user@example.com", mobile="9876501111")

    # Regular user must be rejected with 403 Forbidden
    forbidden_ingest = client.post(
        "/api/v1/admin/schemes/ingest",
        json={"include_verified_catalog": True},
        headers=headers,
    )
    assert forbidden_ingest.status_code == 403

    forbidden_status = client.get("/api/v1/admin/schemes/ingestion-status")
    assert forbidden_status.status_code == 403

    # Elevate user to admin in DB
    user = db_session.scalar(select(User).where(User.email == "regular.user@example.com"))
    assert user is not None
    user.role = UserRole.ADMIN.value
    db_session.commit()

    # Admin can inspect ingestion status and trigger ingestion
    status_resp = client.get("/api/v1/admin/schemes/ingestion-status")
    assert status_resp.status_code == 200
