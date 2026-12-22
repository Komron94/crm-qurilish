import asyncio
import os
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://test:test@localhost/course_crm_test"
)
os.environ.setdefault(
    "JWT_SECRET", "test-secret-0123456789-abcdefghijklmnopqrstuvwxyz-123456789"
)

from app.main import app, health  # noqa: E402


def test_health_and_routes():
    assert health() == {"status": "ok"}
    paths = app.openapi()["paths"]
    for path in (
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/logout-all",
        "/api/v1/crm/users",
        "/api/v1/crm/arizalar",
        "/api/v1/crm/catalog/complexes",
        "/api/v1/crm/inventory/apartments",
        "/api/v1/companies/{slug}/kvartiralar",
    ):
        assert path in paths


def test_refresh_rotation_and_replay_revokes_session():
    from datetime import timedelta

    from fastapi import HTTPException, Response

    from app.core.security import make_refresh
    from app.modules.auth.router import RefreshRequest, refresh
    from app.modules.catalog.models import now
    from app.modules.users.models import RefreshSession, User

    user = User(
        id=1, company_id=1, username="admin", password_hash="unused", role="admin"
    )
    login = RefreshSession(id="a" * 32, user_id=1, expires_at=now() + timedelta(days=1))
    result = MagicMock()
    result.first.return_value = login
    session = MagicMock()
    session.exec = AsyncMock(return_value=result)
    session.get = AsyncMock(return_value=user)
    session.flush = AsyncMock()
    session.commit = AsyncMock()
    original = make_refresh(user, login)

    async def exercise():
        pair = await refresh(
            RefreshRequest(refresh_token=original), session, Response()
        )
        assert pair["refresh_token"] != original
        assert login.generation == 1
        with pytest.raises(HTTPException) as error:
            await refresh(RefreshRequest(refresh_token=original), session, Response())
        assert error.value.status_code == 401
        assert login.revoked
        assert session.commit.await_count == 2

    asyncio.run(exercise())


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="Requires disposable PostgreSQL"
)
def test_login_refresh_and_logout():
    from sqlmodel import Session

    from app.core.db import engine
    from app.core.security import passwords
    from app.modules.catalog.models import Company
    from app.modules.users.models import User

    url = os.environ["TEST_DATABASE_URL"]
    assert make_url(url).database.startswith("course_crm_"), (
        "Test DB must be disposable"
    )
    assert os.environ["DATABASE_URL"] == url
    suffix = uuid.uuid4().hex[:12]
    username = "admin_" + suffix
    password = "test-password-12345"
    with Session(engine()) as session:
        company = Company(slug="test-" + suffix, name="Test")
        session.add(company)
        session.flush()
        session.add(
            User(
                company_id=company.id,
                username=username,
                password_hash=passwords.hash(password),
                role="admin",
            )
        )
        session.commit()
    with TestClient(app) as client:
        assert client.get("/ready").status_code == 200
        response = client.post(
            "/api/v1/auth/login", data={"username": username, "password": password}
        )
        assert response.status_code == 200
        tokens = response.json()
        refreshed = client.post(
            "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
        )
        assert refreshed.status_code == 200
        assert (
            client.post(
                "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
            ).status_code
            == 401
        )
        assert (
            client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": refreshed.json()["refresh_token"]},
            ).status_code
            == 401
        )
        headers = {"Authorization": "Bearer " + refreshed.json()["access_token"]}
        assert client.get("/api/v1/crm/users", headers=headers).status_code == 200
        assert (
            client.post("/api/v1/auth/logout-all", headers=headers).status_code == 204
        )
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
