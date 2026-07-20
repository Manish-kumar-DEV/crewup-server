import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.seed import seed_org


@pytest.fixture()
def db_session():
    # In-memory SQLite, one fresh schema per test — StaticPool keeps the
    # single connection alive for the test's lifetime instead of dropping
    # the DB between statements (SQLite's usual in-memory-per-connection quirk).
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def org_and_admin(db_session):
    return seed_org(db_session, org_name="Acme Inc", admin_email="admin@acme.test", admin_password="hunter22")


@pytest.fixture()
def auth_headers(client, org_and_admin):
    _, user = org_and_admin
    resp = client.post("/auth/login", json={"email": user.email, "password": "hunter22"})
    assert resp.status_code == 200, resp.text
    token = resp.json()["accessToken"]
    return {"Authorization": f"Bearer {token}"}
