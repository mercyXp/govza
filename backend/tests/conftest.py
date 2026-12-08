"""Pytest configuration with isolated temporary SQLite database and seeded state."""

import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ["APP_ENV"] = "development"
os.environ["SECRET_KEY"] = "test-secret-key-for-govza-tests-1234567890"
os.environ["ADMIN_EMAIL"] = "super@govza.example"
os.environ["ADMIN_INITIAL_PASSWORD"] = "TestSuperPass!123"
os.environ["TWILIO_VALIDATE_SIGNATURE"] = "false"
os.environ["OPENAI_API_KEY"] = ""

from app.core.security import hash_password
from app.db.seed import run_seed
from app.db.session import Base, get_db
from app.main import app
from app.models import Role, User


@pytest.fixture()
def test_db(tmp_path):
    db_file = tmp_path / "test_govza.db"
    url = f"sqlite:///{db_file}"
    engine = create_engine(url, connect_args={"check_same_thread": False}, future=True)
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    # Patch SessionLocal used inside WebSocket handler
    import app.api.routes.twilio as twilio_routes
    orig_session_local = twilio_routes.SessionLocal
    twilio_routes.SessionLocal = TestingSessionLocal

    with TestingSessionLocal() as db:
        run_seed(db)
        # Seed one admin and one support_agent for RBAC tests
        from sqlalchemy import select
        admin_role = db.scalar(select(Role).where(Role.name == "admin"))
        agent_role = db.scalar(select(Role).where(Role.name == "support_agent"))
        db.add(
            User(
                email="admin@govza.example",
                full_name="Test Admin",
                password_hash=hash_password("AdminPass!123"),
                role_id=admin_role.id,
                is_active=True,
            )
        )
        db.add(
            User(
                email="agent@govza.example",
                full_name="Test Support Agent",
                password_hash=hash_password("AgentPass!123"),
                role_id=agent_role.id,
                is_active=True,
            )
        )
        db.commit()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestingSessionLocal
    finally:
        app.dependency_overrides.clear()
        twilio_routes.SessionLocal = orig_session_local
        engine.dispose()


@pytest.fixture()
def client(test_db):
    with TestClient(app) as c:
        yield c


def auth_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
