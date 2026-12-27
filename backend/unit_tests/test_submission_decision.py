import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from fastapi import HTTPException

from app.accompaniment import service as s
from app.accompaniment.models import TaskDraft, TaskSubmission


class DecisionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.work = TaskSubmission(
            id=uuid4(), task_id=uuid4(), status="submitted", text="v1", attachment_id=uuid4()
        )
        self.task = SimpleNamespace(
            id=self.work.task_id, status="submitted", current_submission_id=self.work.id
        )
        self.db = Mock(
            scalar=AsyncMock(side_effect=[self.work, 2]),
            flush=AsyncMock(),
            get=AsyncMock(return_value=None),
        )
        self.actor = SimpleNamespace(role="teacher")
        project = SimpleNamespace(id=uuid4(), mentor_id=uuid4())
        for name, value in (
            ("get_task", self.task),
            ("task_project", project),
            ("get_project", project),
        ):
            self.enterContext(patch.object(s, name, AsyncMock(return_value=value)))
        self.enterContext(patch.object(s, "require_mutable"))

    async def decide(self, decision="revision_requested", comment="  fix  "):
        return await s.decide_submission(self.db, self.actor, self.work.id, decision, comment)

    async def test_accept_without_comment(self):
        self.assertEqual(await self.decide("accept", "  "), (self.work, "accepted", 2))
        self.assertEqual(self.work.status, "accepted")
        self.assertIsNone(self.work.decision_comment)
        self.assertIsNotNone(self.work.decided_at)
        self.db.get.assert_not_awaited()

    async def test_revision_creates_draft(self):
        await self.decide()
        draft = self.db.add.call_args.args[0]
        self.assertEqual((draft.text, draft.attachment_id), ("v1", self.work.attachment_id))
        self.assertEqual(self.work.decision_comment, "fix")
        self.assertEqual(self.task.status, "revision_requested")
        self.assertEqual(self.task.status, self.work.status)

    async def test_revision_updates_existing_draft(self):
        draft = TaskDraft(text="old", saved_at_ms=15)
        self.db.get.return_value = draft
        await self.decide()
        self.assertEqual((draft.text, draft.saved_at_ms), ("v1", 15))
        self.db.add.assert_not_called()

    async def reject(self, code):
        with self.assertRaises(HTTPException) as exc:
            await self.decide(comment=" ")
        expected = {"COMMENT_REQUIRED": 422, "STALE_SUBMISSION": 409, "FORBIDDEN": 403}
        self.assertEqual(exc.exception.status_code, expected[code])
        self.assertEqual(exc.exception.detail["code"], code)
        self.db.flush.assert_not_awaited()
        self.assertEqual(self.work.status, "submitted")

    async def test_comment_required(self):
        await self.reject("COMMENT_REQUIRED")

    async def test_stale_before_comment(self):
        self.task.current_submission_id = uuid4()
        await self.reject("STALE_SUBMISSION")

    async def test_wrong_actor(self):
        self.actor.role = "student"
        await self.reject("FORBIDDEN")
