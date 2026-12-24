"""Characterization tests for accompaniment plan projections (no database required)."""

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from app.accompaniment import service
from app.accompaniment.models import (
    AccompanimentAttachment,
    TaskDraft,
)
from app.projects.models import Project


class Rows:
    def __init__(self, rows):
        self.rows = list(rows)

    def all(self):
        return self.rows


class PlanDatabase:
    def __init__(self, plan, tasks=(), *, project=None, drafts=None, submissions=None, attachments=None):
        self.plan = plan
        self.tasks = list(tasks)
        self.project = project or SimpleNamespace(archived_at=None)
        self.drafts = drafts or {}
        self.submissions = submissions or {}
        self.attachments = attachments or {}
        self.scalar = AsyncMock(side_effect=[plan, None])
        self.get = AsyncMock(side_effect=self._get)
        self.scalars = AsyncMock(side_effect=self._scalars)
        self._scalars_calls = 0

    async def _get(self, model, key, **kwargs):
        if model is Project:
            return self.project
        if model is TaskDraft:
            return self.drafts.get(key)
        if model is AccompanimentAttachment:
            return self.attachments.get(key)
        raise AssertionError(f"Unexpected get: {model!r}, {key!r}")

    async def _scalars(self, statement):
        call = self._scalars_calls
        self._scalars_calls += 1
        if call == 0:
            return Rows(self.tasks)
        task = self.tasks[call - 1]
        return Rows(self.submissions.get(task.id, ()))


def task(status, position, *, task_id=None):
    return SimpleNamespace(
        id=task_id or uuid4(), position=position, title=f"Task {position}",
        condition=f"Condition {position}", criteria=[f"Criterion {position}"], status=status,
    )


class PlanOutTests(unittest.IsolatedAsyncioTestCase):
    def plan(self, tasks=(), **kwargs):
        project_id = uuid4()
        plan = SimpleNamespace(id=uuid4(), project_id=project_id)
        return PlanDatabase(plan, tasks, **kwargs), project_id

    async def test_missing_plan_returns_empty_default_projection(self):
        db = PlanDatabase(None)

        result = await service.plan_out(db, uuid4(), owner=True)

        self.assertEqual(result["tasks"], [])
        self.assertIsNone(result["next_task_id"])
        self.assertEqual(result["accepted_count"], 0)
        self.assertFalse(result["plan_completed"])
        db.scalars.assert_not_awaited()

    async def test_existing_plan_with_no_tasks_is_not_completed(self):
        db, project_id = self.plan()

        result = await service.plan_out(db, project_id, owner=True)

        self.assertEqual(result["project_id"], project_id)
        self.assertEqual(result["tasks"], [])
        self.assertIsNone(result["next_task_id"])
        self.assertFalse(result["plan_completed"])

    async def test_owner_gets_draft_and_actions_for_todo_task(self):
        item = task("todo", 1)
        draft = SimpleNamespace(text="Saved", attachment_id=None)
        db, project_id = self.plan([item], drafts={item.id: draft})

        result = await service.plan_out(db, project_id, owner=True)

        projected = result["tasks"][0]
        self.assertEqual(projected["draft_text"], "Saved")
        self.assertIsNone(projected["draft_attachment"])
        self.assertEqual(projected["allowed_actions"], ["save_draft", "preview_check", "submit"])

    async def test_non_owner_does_not_load_or_receive_draft(self):
        item = task("todo", 1)
        db, project_id = self.plan([item], drafts={item.id: SimpleNamespace(text="Private", attachment_id=None)})

        result = await service.plan_out(db, project_id, owner=False)

        self.assertIsNone(result["tasks"][0]["draft_text"])
        self.assertIsNone(result["tasks"][0]["draft_attachment"])
        self.assertEqual(result["tasks"][0]["allowed_actions"], [])
        self.assertNotIn((TaskDraft, item.id), [call.args[:2] for call in db.get.await_args_list])

    async def test_owner_can_edit_revision_requested_task(self):
        item = task("revision_requested", 1)
        db, project_id = self.plan([item])

        result = await service.plan_out(db, project_id, owner=True)

        self.assertEqual(result["tasks"][0]["allowed_actions"], ["save_draft", "preview_check", "submit"])

    async def test_teacher_actions_are_limited_to_submitted_task(self):
        item = task("submitted", 1)
        db, project_id = self.plan([item])

        result = await service.plan_out(db, project_id, owner=False)

        self.assertEqual(result["tasks"][0]["allowed_actions"], ["accept", "request_revision"])

    async def test_archived_project_suppresses_actions_for_every_role(self):
        items = [task("todo", 1), task("submitted", 2)]
        db, project_id = self.plan(items, project=SimpleNamespace(archived_at=object()))

        owner_result = await service.plan_out(db, project_id, owner=True)
        # A fresh fake keeps the owner-specific draft reads independent.
        db, project_id = self.plan(items, project=SimpleNamespace(archived_at=object()))
        teacher_result = await service.plan_out(db, project_id, owner=False)

        self.assertEqual([row["allowed_actions"] for row in owner_result["tasks"]], [[], []])
        self.assertEqual([row["allowed_actions"] for row in teacher_result["tasks"]], [[], []])

    async def test_accepted_count_next_task_and_task_order_are_preserved(self):
        items = [task("accepted", 2), task("todo", 1), task("accepted", 3)]
        db, project_id = self.plan(items)

        result = await service.plan_out(db, project_id, owner=False)

        self.assertEqual([row["id"] for row in result["tasks"]], [row.id for row in items])
        self.assertEqual(result["accepted_count"], 2)
        self.assertEqual(result["next_task_id"], items[1].id)
        self.assertFalse(result["plan_completed"])

    async def test_exactly_five_accepted_tasks_marks_plan_completed(self):
        items = [task("accepted", index) for index in range(1, 6)]
        db, project_id = self.plan(items)

        result = await service.plan_out(db, project_id, owner=False)

        self.assertEqual(result["accepted_count"], 5)
        self.assertIsNone(result["next_task_id"])
        self.assertTrue(result["plan_completed"])

    async def test_submission_projection_and_attachment_metadata_are_kept(self):
        item = task("submitted", 1)
        attachment_id = uuid4()
        submission = SimpleNamespace(
            id=uuid4(), number=2, request_key="key", text="Answer", status="submitted",
            decision_comment=None, created_at="when", attachment_id=attachment_id,
        )
        attachment = SimpleNamespace(
            id=attachment_id, filename="notes.pdf", content_type="application/pdf", size=17,
        )
        db, project_id = self.plan(
            [item], submissions={item.id: [submission]}, attachments={attachment_id: attachment}
        )

        result = await service.plan_out(db, project_id, owner=False)

        self.assertEqual(result["tasks"][0]["submissions"], [{
            "id": submission.id, "number": 2, "request_key": "key", "text": "Answer",
            "status": "submitted", "decision_comment": None, "created_at": "when",
            "attachment": {"id": attachment_id, "filename": "notes.pdf",
                           "content_type": "application/pdf", "size": 17},
        }])


if __name__ == "__main__":
    unittest.main()


