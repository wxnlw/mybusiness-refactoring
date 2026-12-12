"""HTTP integration: real routing, dependencies, validation and error serialization.

Only authentication lookup and the database boundary are replaced. No PostgreSQL
or external AI service is required. These are not database integration tests.
"""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import SQLAlchemyError

from app.auth.dependencies import get_current_user
from app.auth.schemas import Actor, Profile
from app.config import get_settings
from app.database import get_db
from app.main import app


class HttpContractTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.environment = patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql+asyncpg://test:test@localhost/unused",
                "JWT_SECRET": "http-test-only-signing-key-with-32-characters",
                "PUBLIC_ORIGIN": "https://mybusiness.test",
            },
        )
        self.environment.start()
        get_settings.cache_clear()
        self.previous_overrides = app.dependency_overrides.copy()
        self.db = SimpleNamespace(execute=AsyncMock(), scalars=AsyncMock(return_value=[]))
        identifier = uuid4()
        self.actor = Actor(
            user_id=identifier,
            role="student",
            permissions=frozenset({"projects:read"}),
            profile=Profile(id=identifier, role="student", email="test@example.com"),
        )

        async def database():
            yield self.db

        async def authenticated_actor():
            return self.actor

        app.dependency_overrides[get_db] = database
        app.dependency_overrides[get_current_user] = authenticated_actor
        self.client = AsyncClient(
            transport=ASGITransport(app=app, raise_app_exceptions=False),
            base_url="https://mybusiness.test",
        )

    async def asyncTearDown(self):
        await self.client.aclose()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.previous_overrides)
        get_settings.cache_clear()
        self.environment.stop()

    async def test_health_returns_ok_after_a_database_probe(self):
        response = await self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        self.db.execute.assert_awaited_once()
        self.assertEqual(str(self.db.execute.await_args.args[0]), "SELECT 1")

    async def test_database_failure_has_a_structured_503_response(self):
        self.db.execute.side_effect = SQLAlchemyError("private connection details")
        response = await self.client.get("/health")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "DATABASE_UNAVAILABLE")
        self.assertNotIn("private connection details", response.text)
        self.db.execute.assert_awaited_once()

    async def test_missing_permission_returns_403_without_querying_projects(self):
        self.actor.permissions = frozenset()
        response = await self.client.get("/api/v1/projects")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["detail"]["code"], "FORBIDDEN")
        self.db.scalars.assert_not_awaited()

    async def test_allowed_actor_gets_an_empty_project_list(self):
        response = await self.client.get("/api/v1/projects")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])
        self.db.scalars.assert_awaited_once()

    async def test_invalid_search_limit_is_rejected_before_a_query(self):
        response = await self.client.get("/api/v1/mentors/search?limit=101")
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"][0]["loc"], ["query", "limit"])
        self.db.scalars.assert_not_awaited()

    async def test_login_validation_does_not_echo_a_submitted_password(self):
        response = await self.client.post(
            "/api/v1/auth/login",
            headers={"Origin": "https://mybusiness.test"},
            json={
                "email": "test@example.com",
                "password": "private-password",
                "device_id": "invalid space",
            },
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json(), {"detail": "Некорректные данные"})
        self.assertNotIn("private-password", response.text)
        self.db.execute.assert_not_awaited()
