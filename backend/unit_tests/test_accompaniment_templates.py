"""Plan creation uses ordered, named templates for each audience."""

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

from app.accompaniment import service
from app.accompaniment.models import AccompanimentPlan, AccompanimentTask
from app.accompaniment.templates import TASKS_BY_AUDIENCE, TaskTemplate
from app.audience import Audience


class CreatePlanTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = SimpleNamespace(
            scalar=AsyncMock(return_value=None),
            get=AsyncMock(return_value=None),
            add=Mock(),
            add_all=Mock(),
            flush=AsyncMock(),
        )
        self.plan_id = uuid4()
        self.db.add.side_effect = lambda plan: setattr(plan, "id", self.plan_id)
        self.project_id = uuid4()

    async def assert_persists_templates(self, audience):
        plan = await service.create_plan(self.db, self.project_id, audience.value)
        self.assertIsInstance(plan, AccompanimentPlan)
        self.assertEqual(plan.project_id, self.project_id)
        tasks = self.db.add_all.call_args.args[0]
        templates = TASKS_BY_AUDIENCE[audience]
        self.assertEqual(len(tasks), 5)
        self.assertEqual(len(tasks), len(templates))
        for position, (task, template) in enumerate(zip(tasks, templates, strict=True), start=1):
            self.assertIsInstance(task, AccompanimentTask)
            self.assertIsInstance(template, TaskTemplate)
            self.assertEqual(
                (task.plan_id, task.position, task.status), (self.plan_id, position, "todo")
            )
            self.assertEqual(
                (task.title, task.condition, task.criteria),
                (template.title, template.condition, list(template.criteria)),
            )
            task.criteria.append("local change")
            self.assertNotIn("local change", template.criteria)
        self.assertEqual(self.db.flush.await_count, 2)
        self.db.get.assert_not_awaited()

    async def test_student_templates(self):
        await self.assert_persists_templates(Audience.STUDENT)

    async def test_self_employed_templates(self):
        await self.assert_persists_templates(Audience.SELF_EMPLOYED)

    async def test_startup_templates(self):
        await self.assert_persists_templates(Audience.STARTUP)

    async def test_existing_plan_is_returned_without_writes(self):
        existing = AccompanimentPlan(id=self.plan_id)
        self.db.scalar.return_value = existing
        self.assertIs(await service.create_plan(self.db, self.project_id), existing)
        self.db.get.assert_not_awaited()
        self.db.add.assert_not_called()
        self.db.add_all.assert_not_called()
        self.db.flush.assert_not_awaited()

    async def assert_resolved_audience(self, project, expected):
        self.db.get.return_value = project
        await service.create_plan(self.db, self.project_id)
        tasks = self.db.add_all.call_args.args[0]
        self.assertEqual(
            [task.title for task in tasks],
            [template.title for template in TASKS_BY_AUDIENCE[expected]],
        )

    async def test_project_supplies_audience(self):
        await self.assert_resolved_audience(
            SimpleNamespace(project_audience=Audience.STARTUP), Audience.STARTUP
        )

    async def test_missing_project_audience_defaults_to_student(self):
        await self.assert_resolved_audience(
            SimpleNamespace(project_audience=None), Audience.STUDENT
        )

    async def test_missing_project_defaults_to_student(self):
        await self.assert_resolved_audience(None, Audience.STUDENT)

    async def test_invalid_audience_fails_before_writes(self):
        with self.assertRaises(ValueError):
            await service.create_plan(self.db, self.project_id, "unknown")
        self.db.add.assert_not_called()
        self.db.add_all.assert_not_called()
        self.db.flush.assert_not_awaited()
