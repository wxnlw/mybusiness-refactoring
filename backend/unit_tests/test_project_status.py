"""Project response status and lazy query characterization."""

import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from app.projects.service import as_output


class ScalarDB:
    def __init__(self, value=None):
        self.value = value
        self.scalar_calls = 0

    async def scalar(self, statement):
        self.scalar_calls += 1
        return self.value


def project(*, archived_at=None, mentor_id=None):
    return SimpleNamespace(
        id=uuid4(), user_id=uuid4(), mentor_id=mentor_id, title="Проект",
        industry="food_service", stage="idea", project_audience="startup",
        audience="Студенты", problem="Очередь", solution_benefit="Быстрая выдача",
        mentor_request="Проверить спрос", questionnaire_version=3, archived_at=archived_at,
    )


class ProjectStatusTests(unittest.IsolatedAsyncioTestCase):
    async def assert_status(self, row, scalar_value, expected, query_count):
        db = ScalarDB(scalar_value)
        result = await as_output(db, row)
        self.assertEqual(result.status, expected)
        self.assertEqual(db.scalar_calls, query_count)
        self.assertEqual(result.questionnaire_version, 3)

    async def test_archived_precedes_assigned_and_pending(self):
        await self.assert_status(
            project(archived_at=datetime.now(timezone.utc), mentor_id=uuid4()),
            uuid4(), "archived", 0,
        )

    async def test_archived_without_mentor_still_precedes_pending(self):
        await self.assert_status(
            project(archived_at=datetime.now(timezone.utc)), uuid4(), "archived", 0,
        )

    async def test_assigned_precedes_pending(self):
        await self.assert_status(project(mentor_id=uuid4()), uuid4(), "accompaniment", 0)

    async def test_assigned_without_pending_is_accompaniment(self):
        await self.assert_status(project(mentor_id=uuid4()), None, "accompaniment", 0)

    async def test_pending_application_means_waiting_mentor(self):
        await self.assert_status(project(), uuid4(), "waiting_mentor", 1)

    async def test_no_pending_application_means_draft(self):
        await self.assert_status(project(), None, "draft", 1)

    async def test_draft_status_queries_application_state_once(self):
        db = ScalarDB()
        result = await as_output(db, project())
        self.assertEqual(result.status, "draft")
        self.assertEqual(db.scalar_calls, 1)

    async def test_archived_status_skips_application_query(self):
        db = ScalarDB(uuid4())
        result = await as_output(db, project(archived_at=datetime.now(timezone.utc)))
        self.assertEqual(result.status, "archived")
        self.assertEqual(db.scalar_calls, 0)


if __name__ == "__main__":
    unittest.main()
