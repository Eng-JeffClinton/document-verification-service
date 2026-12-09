import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))  # backend/ on the path

import pyotp
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings as app_settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.enums import StaffRole
from app.models.user import StaffUser


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """
    A fresh SQLite database and isolated storage/keys directories per test —
    tests never share state and never touch the developer's own app.db.
    Blockchain is disabled so tests don't depend on a running Hardhat node;
    app/services/blockchain.py is designed to degrade gracefully for exactly
    this reason (see its docstring), so issuance still works, just without an
    anchor.
    """
    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(app_settings, "documents_dir", str(tmp_path / "documents"))
    monkeypatch.setattr(app_settings, "keys_dir", str(tmp_path / "keys"))
    monkeypatch.setattr(app_settings, "blockchain_enabled", False)

    with TestClient(app) as test_client:
        test_client._session_factory = TestingSessionLocal  # handy for fixtures that need direct DB access
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture()
def platform_admin_token(client):
    """Creates a platform admin directly (there's no self-serve signup for this role) and logs in."""
    db = client._session_factory()
    try:
        admin = StaffUser(
            institution_id=None,
            full_name="Platform Admin",
            email="admin@platform.cm",
            hashed_password=hash_password("PlatformPass123!"),
            role=StaffRole.PLATFORM_ADMIN,
        )
        db.add(admin)
        db.commit()
    finally:
        db.close()

    response = client.post("/api/auth/login", json={"email": "admin@platform.cm", "password": "PlatformPass123!"})
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture()
def approved_institution(client, platform_admin_token):
    """
    Registers an institution, approves it as the platform admin (granting
    free credits), and returns tokens for its two staff members plus the
    template needed to issue documents.
    """
    register = client.post(
        "/api/auth/register-institution",
        json={
            "institution_name": "Test University",
            "official_email": "records@testuni.cm",
            "admin_full_name": "Alice Admin",
            "admin_email": "alice@testuni.cm",
            "admin_password": "StrongPass123!",
        },
    )
    assert register.status_code == 201
    institution_id = register.json()["institution"]["id"]

    admin_headers = _login_headers(client, "alice@testuni.cm", "StrongPass123!")

    approve = client.post(
        f"/api/institutions/{institution_id}/approve",
        headers={"Authorization": f"Bearer {platform_admin_token}"},
    )
    assert approve.status_code == 200
    assert approve.json()["issuance_credits"] > 0

    approver = client.post(
        "/api/institutions/staff",
        json={"full_name": "Anna Approver", "email": "anna@testuni.cm", "password": "ApprPass123!", "role": "approver"},
        headers=admin_headers,
    )
    assert approver.status_code == 201
    approver_headers = _login_headers(client, "anna@testuni.cm", "ApprPass123!")

    template = client.post(
        "/api/templates",
        json={"name": "Certificate", "layout": {"page_size": "A4", "elements": [{"type": "text", "data_field": "holder_name", "x": 100, "y": 200}]}},
        headers=admin_headers,
    )
    assert template.status_code == 201

    return {
        "institution_id": institution_id,
        "admin_headers": admin_headers,
        "approver_headers": approver_headers,
        "template_id": template.json()["id"],
    }


def _login_headers(client, email, password, totp_secret=None):
    payload = {"email": email, "password": password}
    if totp_secret:
        payload["totp_code"] = pyotp.TOTP(totp_secret).now()
    response = client.post("/api/auth/login", json=payload)
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
