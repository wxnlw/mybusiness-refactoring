"""Application detail visibility policy characterization (no DB required)."""

import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from fastapi import HTTPException

from app.applications import service
from app.auth.schemas import Actor
from app.projects.schemas import ProjectOut


class DB:
    def __init__(self, application, project):
        self.rows = [application, project]
        self.get = AsyncMock(side_effect=self._get)

    async def _get(self, model, key):
        return self.rows.pop(0)


def application(*, status="pending"):
    return SimpleNamespace(
        id=uuid4(), project_id=uuid4(), mentor_id=uuid4(), status=status,
        created_at=datetime.now(timezone.utc), decided_at=None, reason=None,
    )


def project(*, owner_id, mentor_id=None):
    return SimpleNamespace(
        id=uuid4(), user_id=owner_id, mentor_id=mentor_id, title="Проект",
        industry="food_service", stage="idea", project_audience="startup",
        audience="Студенты", problem="Очередь", solution_benefit="Быстрая выдача",
        mentor_request="Проверить спрос", questionnaire_version=2, archived_at=None,
    )


def actor(role, user_id):
    return Actor(
        user_id=user_id, role=role, permissions=frozenset(),
        profile={"id": user_id, "role": role, "email": "user@example.test"},
    )


class DetailVisibilityTests(unittest.IsolatedAsyncioTestCase):
    async def run_detail(self, *, role, is_owner=False, status="pending",
                         assigned_to_own=False, own_mentor=True):
        owner_id = uuid4()
        mentor_id = uuid4()
        user_id = owner_id if is_owner else uuid4()
        app_row = application(status=status)
        app_row.mentor_id = mentor_id
        project_row = project(owner_id=owner_id,
                              mentor_id=mentor_id if assigned_to_own else None)
        db = DB(app_row, project_row)
        projected = ProjectOut(
            title=project_row.title, industry=project_row.industry, stage=project_row.stage,
            project_audience=project_row.project_audience, audience=project_row.audience,
            problem=project_row.problem, solution_benefit=project_row.solution_benefit,
            mentor_request=project_row.mentor_request, id=project_row.id, user_id=owner_id,
            mentor_id=project_row.mentor_id, questionnaire_version=2, archived_at=None,
            status="draft",
        )

        async def mentor_lookup(*args):
            return mentor_id if own_mentor else uuid4()

        async def projection(*args):
            return projected

        actor_row = actor(role, user_id)
        with (
            patch.object(service, "mentor_id", mentor_lookup),
            patch.object(service, "as_output", projection),
        ):
            try:
                result = await service.detail(app_row.id, actor_row, db)
            except HTTPException as error:
                return app_row, db, error
        return result, db, None

    async def test_student_owner_can_read_pending_application(self):
        result, db, error = await self.run_detail(role="student", is_owner=True)
        self.assertIsNone(error)
        self.assertIsNotNone(result.project)
        self.assertEqual(db.get.await_count, 2)

    async def test_student_owner_can_read_closed_application(self):
        result, _, error = await self.run_detail(role="student", is_owner=True, status="rejected")
        self.assertIsNone(error)
        self.assertEqual(result.status, "rejected")

    async def test_other_student_cannot_read_application_and_receives_404(self):
        _, db, error = await self.run_detail(role="student", is_owner=False)
        self.assertEqual(error.status_code, 404)
        self.assertEqual(db.get.await_count, 2)

    async def test_mentor_can_read_pending_application_assigned_to_them(self):
        result, _, error = await self.run_detail(role="teacher", status="pending")
        self.assertIsNone(error)
        self.assertEqual(result.status, "pending")

    async def test_mentor_can_read_closed_application_when_project_is_assigned_to_them(self):
        result, _, error = await self.run_detail(
            role="teacher", status="accepted", assigned_to_own=True,
        )
        self.assertIsNone(error)
        self.assertEqual(result.status, "accepted")

    async def test_mentor_cannot_read_closed_application_for_unassigned_project(self):
        _, _, error = await self.run_detail(role="teacher", status="accepted")
        self.assertEqual(error.status_code, 404)

    async def test_mentor_can_read_rejected_application_when_project_is_assigned_to_them(self):
        result, _, error = await self.run_detail(
            role="teacher", status="rejected", assigned_to_own=True,
        )
        self.assertIsNone(error)
        self.assertEqual(result.status, "rejected")

    async def test_application_for_another_mentors_inbox_is_hidden(self):
        _, _, error = await self.run_detail(role="teacher", own_mentor=False)
        self.assertEqual(error.status_code, 404)

    async def test_missing_application_uses_same_404(self):
        db = DB(None, None)
        with self.assertRaises(HTTPException) as raised:
            await service.detail(uuid4(), actor("student", uuid4()), db)
        self.assertEqual(raised.exception.status_code, 404)
        self.assertEqual(db.get.await_count, 1)

    async def test_missing_project_uses_same_404(self):
        row = application()
        db = DB(row, None)
        with self.assertRaises(HTTPException) as raised:
            await service.detail(row.id, actor("student", uuid4()), db)
        self.assertEqual(raised.exception.status_code, 404)
        self.assertEqual(db.get.await_count, 2)


if __name__ == "__main__":
    unittest.main()
