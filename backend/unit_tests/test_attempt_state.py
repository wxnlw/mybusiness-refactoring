import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from app.learning import service
from app.learning.assessment import CheckDecision
from app.learning.models import Attempt


class AttemptStateTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.claim = uuid4()
        self.deadline = datetime(2026, 12, 17, tzinfo=timezone.utc)
        self.attempt = Attempt(
            id=uuid4(), user_id=uuid4(), status="checking", remarks=[],
            check_id=self.claim, check_deadline=self.deadline,
        )
        self.step = SimpleNamespace(id="step-1")
        self.db = SimpleNamespace(get=AsyncMock(return_value=None))

    async def test_acceptance_records_one_new_credit(self):
        with patch.object(service, "record_credit", new_callable=AsyncMock) as credit:
            result = await service.save_decision(
                self.db, self.attempt, self.step, CheckDecision(accepted=True, remarks=[])
            )
        self.assertTrue(result)
        self.assertEqual(self.attempt.status, "accepted")
        self.assertIsNone(self.attempt.check_id)
        self.assertIsNone(self.attempt.check_deadline)
        credit.assert_awaited_once_with(
            self.db, self.attempt.user_id, self.step, self.attempt.id
        )

    async def test_existing_credit_is_not_duplicated(self):
        self.db.get.return_value = object()
        with patch.object(service, "record_credit", new_callable=AsyncMock) as credit:
            result = await service.save_decision(
                self.db, self.attempt, self.step, CheckDecision(accepted=True, remarks=["Принято"])
            )
        self.assertFalse(result)
        self.assertEqual(self.attempt.remarks, ["Принято"])
        credit.assert_not_awaited()

    async def test_rejection_stores_remarks_without_querying_credit(self):
        with patch.object(service, "record_credit", new_callable=AsyncMock) as credit:
            result = await service.save_decision(
                self.db, self.attempt, self.step,
                CheckDecision(accepted=False, remarks=["Укажите клиента"]),
            )
        self.assertFalse(result)
        self.assertEqual(self.attempt.status, "rejected")
        self.assertEqual(self.attempt.remarks, ["Укажите клиента"])
        self.assertIsNone(self.attempt.check_id)
        self.db.get.assert_not_awaited()
        credit.assert_not_awaited()

    def test_outage_releases_check_without_losing_answer(self):
        self.attempt.answer = "Мой ответ"
        self.attempt.mark_check_unavailable()
        self.assertEqual(self.attempt.status, "check_unavailable")
        self.assertEqual(self.attempt.answer, "Мой ответ")
        self.assertIsNone(self.attempt.check_id)
        self.assertIsNone(self.attempt.check_deadline)

    def test_prefill_starts_without_revoking_acceptance(self):
        self.attempt.status = "accepted"
        self.attempt.start_prefill(self.claim, self.deadline)
        self.assertEqual(self.attempt.status, "accepted")
        self.assertEqual(self.attempt.prefill_status, "checking")
        self.assertEqual(self.attempt.check_id, self.claim)
        self.assertEqual(self.attempt.check_deadline, self.deadline)

    def test_successful_prefill_keeps_fields_and_acceptance(self):
        self.attempt.status = "accepted"
        self.attempt.finish_prefill({"title": "Кофе"})
        self.assertEqual(self.attempt.prefill_status, "succeeded")
        self.assertEqual(self.attempt.project_prefill, {"title": "Кофе"})
        self.assertEqual(self.attempt.status, "accepted")
        self.assertIsNone(self.attempt.check_id)
        self.assertIsNone(self.attempt.check_deadline)

    def test_empty_extraction_is_success_not_failure(self):
        self.attempt.finish_prefill({})
        self.assertEqual(self.attempt.prefill_status, "succeeded")
        self.assertEqual(self.attempt.project_prefill, {})

    def test_failed_prefill_does_not_undo_accepted_answer(self):
        self.attempt.status = "accepted"
        self.attempt.project_prefill = {"title": "old"}
        self.attempt.finish_prefill(None)
        self.assertEqual(self.attempt.prefill_status, "failed")
        self.assertIsNone(self.attempt.project_prefill)
        self.assertEqual(self.attempt.status, "accepted")
        self.assertIsNone(self.attempt.check_id)
