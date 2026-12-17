import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from fastapi import HTTPException

from app.ai.client import CheckUnavailable
from app.learning import service
from app.learning.assessment import CheckDecision
from app.learning.check_context import SubmissionCheck
from app.learning.models import Attempt
from app.learning.schemas import SubmissionIn
from app.projects.bootstrap import ProjectPrefill


class SubmissionCheckTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.check = SubmissionCheck(user_id=uuid4(), attempt_id=uuid4(), check_id=uuid4())
        self.attempt = Attempt(
            check_id=self.check.check_id, check_deadline=None, status="checking",
            prefill_status=None, project_prefill=None,
        )
        self.db = MagicMock()
        self.db.get = AsyncMock(return_value=self.attempt)
        self.ai = SimpleNamespace(complete=AsyncMock())
        self.step = SimpleNamespace(type="final")
        self.data = SubmissionIn(answer="Ответ ученика", request_key="test")

    async def test_checked_attempt_locks_owner_and_reloads_attempt(self):
        with patch.object(service, "lock_user", new_callable=AsyncMock) as lock:
            result = await service.checked_attempt(self.db, self.check)
        self.assertIs(result, self.attempt)
        lock.assert_awaited_once_with(self.db, self.check.user_id)
        self.db.get.assert_awaited_once_with(service.Attempt, self.check.attempt_id, populate_existing=True)

    async def test_missing_or_replaced_attempt_is_rejected(self):
        for attempt in (None, SimpleNamespace(check_id=uuid4())):
            with self.subTest(attempt=attempt):
                self.db.get.return_value = attempt
                with (
                    patch.object(service, "lock_user", new_callable=AsyncMock),
                    self.assertRaises(HTTPException) as error,
                ):
                    await service.checked_attempt(self.db, self.check)
                self.assertEqual(error.exception.status_code, 409)
                self.assertEqual(error.exception.detail["code"], "STALE_CHECK")

    async def test_final_acceptance_keeps_same_claim_for_prefill(self):
        self.ai.complete.return_value = CheckDecision(accepted=True, remarks=[])
        with (
            patch.object(service, "learning_context", new_callable=AsyncMock, return_value={}),
            patch.object(service, "checked_attempt", new_callable=AsyncMock, return_value=self.attempt) as checked,
            patch.object(service, "require_available", new_callable=AsyncMock) as available,
            patch.object(service, "save_decision", new_callable=AsyncMock, return_value=True),
        ):
            result = await service.check_written(self.db, self.ai, self.check, self.step, self.data)
        self.assertIsNone(result)
        checked.assert_awaited_once_with(self.db, self.check)
        available.assert_awaited_once_with(self.db, self.check.user_id, self.step)
        self.assertEqual(self.attempt.prefill_status, "checking")
        self.assertEqual(self.attempt.check_id, self.check.check_id)
        self.assertIsNotNone(self.attempt.check_deadline)
        self.assertEqual(json.loads(self.ai.complete.await_args.args[1])["answer"], self.data.answer)

    async def test_unavailable_check_clears_claim_and_returns_503(self):
        self.ai.complete.side_effect = CheckUnavailable("offline")
        with (
            patch.object(service, "learning_context", new_callable=AsyncMock, return_value={}),
            patch.object(service, "checked_attempt", new_callable=AsyncMock, return_value=self.attempt),
            self.assertRaises(HTTPException) as error,
        ):
            await service.check_written(self.db, self.ai, self.check, self.step, self.data)
        self.assertEqual(error.exception.status_code, 503)
        self.assertEqual(self.attempt.status, "check_unavailable")
        self.assertIsNone(self.attempt.check_id)
        self.assertIsNone(self.attempt.check_deadline)

    async def test_rejected_answer_returns_submission_without_prefill(self):
        self.ai.complete.return_value = CheckDecision(accepted=False, remarks=["Уточните шаг"])
        with (
            patch.object(service, "learning_context", new_callable=AsyncMock, return_value={}),
            patch.object(service, "checked_attempt", new_callable=AsyncMock, return_value=self.attempt),
            patch.object(service, "require_available", new_callable=AsyncMock) as available,
            patch.object(service, "save_decision", new_callable=AsyncMock, return_value=False) as save,
            patch.object(service, "submission_out", new_callable=AsyncMock, return_value="rejected"),
        ):
            result = await service.check_written(self.db, self.ai, self.check, self.step, self.data)
        self.assertEqual(result, "rejected")
        available.assert_not_awaited()
        save.assert_awaited_once_with(self.db, self.attempt, self.step, self.ai.complete.return_value)
        self.assertIsNone(self.attempt.prefill_status)

    async def test_stale_check_does_not_save_decision(self):
        self.ai.complete.return_value = CheckDecision(accepted=True, remarks=[])
        self.db.get.return_value = SimpleNamespace(check_id=uuid4())
        with (
            patch.object(service, "learning_context", new_callable=AsyncMock, return_value={}),
            patch.object(service, "lock_user", new_callable=AsyncMock),
            patch.object(service, "save_decision", new_callable=AsyncMock) as save,
            self.assertRaises(HTTPException) as error,
        ):
            await service.check_written(self.db, self.ai, self.check, self.step, self.data)
        self.assertEqual(error.exception.detail["code"], "STALE_CHECK")
        save.assert_not_awaited()

    async def test_stale_prefill_does_not_update_attempt(self):
        self.ai.complete.return_value = ProjectPrefill(title="Проект")
        self.db.get.return_value = SimpleNamespace(check_id=uuid4())
        with (
            patch.object(service, "lock_user", new_callable=AsyncMock),
            patch.object(service, "submission_out", new_callable=AsyncMock) as response,
            self.assertRaises(HTTPException) as error,
        ):
            await service.extract_prefill(self.db, self.ai, self.check, self.step, self.data)
        self.assertEqual(error.exception.detail["code"], "STALE_CHECK")
        response.assert_not_awaited()

    async def test_prefill_success_and_failure_release_claim(self):
        for outcome, status, fields in (
            (ProjectPrefill(title="Проект"), "succeeded", {"title": "Проект"}),
            (CheckUnavailable("offline"), "failed", None),
        ):
            with self.subTest(status=status):
                self.attempt.check_id = self.check.check_id
                self.ai.complete.reset_mock(side_effect=True)
                if isinstance(outcome, Exception):
                    self.ai.complete.side_effect = outcome
                else:
                    self.ai.complete.return_value = outcome
                with (
                    patch.object(service, "checked_attempt", new_callable=AsyncMock, return_value=self.attempt) as checked,
                    patch.object(service, "submission_out", new_callable=AsyncMock, return_value="response") as response,
                ):
                    result = await service.extract_prefill(self.db, self.ai, self.check, self.step, self.data)
                self.assertEqual(result, "response")
                checked.assert_awaited_once_with(self.db, self.check)
                response.assert_awaited_once_with(self.db, self.check.user_id, self.attempt, self.step)
                self.assertEqual(self.attempt.prefill_status, status)
                self.assertEqual(self.attempt.project_prefill, fields)
                self.assertIsNone(self.attempt.check_id)
                self.assertIsNone(self.attempt.check_deadline)
