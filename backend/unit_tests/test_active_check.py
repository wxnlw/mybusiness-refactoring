import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from fastapi import HTTPException

from app.learning import service as s


class ActiveCheckTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.db = MagicMock()
        self.db.scalar = AsyncMock()
        self.db.begin.return_value = MagicMock()
        self.user = uuid4()
        self.step = SimpleNamespace(id="lesson", type="written", options=None)
        self.data = s.SubmissionIn(answer="hello", request_key="one")
        for name, value in (
            ("lock_user", None),
            ("get_step", self.step),
            ("require_available", None),
        ):
            self.enterContext(patch.object(s, name, AsyncMock(return_value=value)))

    async def conflict(self, prior):
        self.db.scalar.side_effect = [prior, uuid4()]
        with self.assertRaises(HTTPException) as exc:
            await s.submit(self.db, None, self.user, self.step.id, self.data)
        self.assertEqual(exc.exception.detail["code"], "CHECK_IN_PROGRESS")
        query = self.db.scalar.call_args.args[0].compile()
        self.assertIn(self.user, query.params.values())
        self.assertIn("lesson", query.params.values())
        self.assertIn("checking", query.params.values())
        self.assertIn("check_deadline >", str(query))
        self.db.add.assert_not_called()
        return query

    async def test_new_attempt_blocks_on_any_active_check(self):
        self.assertNotIn(".id !=", str(await self.conflict(None)))

    async def test_retry_excludes_own_id(self):
        prior = s.Attempt(id=uuid4(), answer="hello", status="checking")
        query = await self.conflict(prior)
        self.assertIn(".id !=", str(query))
        self.assertIn(prior.id, query.params.values())

    async def test_finished_retry_does_not_query_again(self):
        prior = s.Attempt(id=uuid4(), answer="hello", status="accepted")
        self.db.scalar.return_value = prior
        with patch.object(s, "submission_out", AsyncMock(return_value="saved")):
            result = await s.submit(self.db, None, self.user, self.step.id, self.data)
        self.assertEqual(result, "saved")
        self.db.scalar.assert_awaited_once()

    async def test_changed_answer_fails_before_check(self):
        self.db.scalar.return_value = s.Attempt(answer="old")
        with self.assertRaises(HTTPException) as exc:
            await s.start_submission(self.db, self.user, self.step.id, self.data)
        self.assertEqual(exc.exception.detail["code"], "REQUEST_KEY_REUSED")
        self.db.scalar.assert_awaited_once()
