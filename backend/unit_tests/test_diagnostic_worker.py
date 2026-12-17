"""Characterization tests for the diagnostic worker's claim lifecycle.

These tests replace the database session and AI service with in-memory fakes.
They exercise the real ``process_diagnostic`` coroutine without opening a
database connection or making network requests.
"""

import asyncio
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from app.ai.client import CheckUnavailable
from app.audience import Audience
from app.diagnostic import worker
from app.diagnostic.models import Diagnostic
from app.diagnostic.service import DIAGNOSTIC_VERSIONS


class AsyncContext:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return False


class FakeSession:
    def __init__(self, attempt=None, step_ids=()):
        self.attempt = attempt
        self.step_ids = list(step_ids)
        self.get = AsyncMock(side_effect=self._get)
        self.scalars = AsyncMock(return_value=self.step_ids)
        self.execute = AsyncMock()
        self.flush = AsyncMock()
        self.begin = Mock(return_value=AsyncContext())
        self.statements = []
        self.scalars.side_effect = self._scalars

    async def _get(self, model, identity, **kwargs):
        return self.attempt

    async def _scalars(self, statement):
        self.statements.append(statement)
        return self.step_ids


class FakeSessionFactory:
    def __init__(self, *sessions):
        self.sessions = list(sessions)
        self.opened_sessions = []

    def __call__(self):
        session = self.sessions[len(self.opened_sessions)]
        self.opened_sessions.append(session)
        return SessionContext(session)


class SessionContext:
    def __init__(self, session):
        self.session = session

    async def __aenter__(self):
        return self.session

    async def __aexit__(self, exc_type, exc_value, traceback):
        return False


def checking_attempt(*, status="checking", deadline=None, answers=None):
    return Diagnostic(
        user_id=uuid4(),
        current_question_id="q1",
        status=status,
        check_deadline=deadline,
        check_id=None,
        answers=answers or {"q1": "answer"},
        version=DIAGNOSTIC_VERSIONS[Audience.STUDENT],
        scores=None,
        check_unavailable=False,
    )


class ProcessDiagnosticTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.user_id = uuid4()
        self.now = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
        self.version = DIAGNOSTIC_VERSIONS[Audience.STUDENT]

    async def run_worker(self, factory, score_result=None, score_error=None):
        score_answers = AsyncMock(return_value=score_result or {})
        if score_error is not None:
            score_answers.side_effect = score_error

        with (
            patch.object(worker, "utcnow", return_value=self.now),
            patch.object(worker, "lock_user", new_callable=AsyncMock) as lock_user,
            patch.object(worker, "get_questions", new_callable=AsyncMock) as get_questions,
            patch.object(worker, "score_answers", score_answers),
            patch.object(worker, "finish_if_ready", new_callable=AsyncMock) as finish_if_ready,
            patch.object(worker, "release_check", new_callable=AsyncMock) as release_check,
        ):
            get_questions.return_value = [SimpleNamespace(id="q1")]
            result = await worker.process_diagnostic(
                self.user_id, factory, ai_client=object(), version=self.version
            )

        return result, score_answers, lock_user, finish_if_ready, release_check

    async def test_missing_diagnostic_is_left_unclaimed(self):
        session = FakeSession()
        result, score_answers, _, _, _ = await self.run_worker(
            FakeSessionFactory(session)
        )

        self.assertFalse(result)
        score_answers.assert_not_awaited()
        self.assertEqual(len(session.get.await_args_list), 1)

    async def test_non_checking_diagnostic_is_left_unclaimed(self):
        session = FakeSession(checking_attempt(status="in_progress", deadline=self.now))
        result, score_answers, _, _, _ = await self.run_worker(
            FakeSessionFactory(session)
        )

        self.assertFalse(result)
        score_answers.assert_not_awaited()
        self.assertIsNone(session.attempt.check_id)

    async def test_missing_lease_deadline_is_left_unclaimed(self):
        session = FakeSession(checking_attempt(deadline=None))
        result, score_answers, _, _, _ = await self.run_worker(
            FakeSessionFactory(session)
        )

        self.assertFalse(result)
        score_answers.assert_not_awaited()
        self.assertIsNone(session.attempt.check_id)

    async def test_unexpired_lease_is_left_unclaimed(self):
        session = FakeSession(checking_attempt(deadline=self.now + timedelta(seconds=1)))
        result, score_answers, _, _, _ = await self.run_worker(
            FakeSessionFactory(session)
        )

        self.assertFalse(result)
        score_answers.assert_not_awaited()
        self.assertIsNone(session.attempt.check_id)

    async def test_success_completes_the_attempt_and_credits_eligible_steps(self):
        attempt = checking_attempt(deadline=self.now, answers={"q1": "student answer"})
        first_session = FakeSession(attempt=attempt)
        final_session = FakeSession(attempt=attempt, step_ids=["optional-step"])
        factory = FakeSessionFactory(first_session, final_session)
        scores = {"track-1": 2}

        result, score_answers, lock_user, finish_if_ready, release_check = (
            await self.run_worker(factory, score_result=scores)
        )

        self.assertTrue(result)
        score_answers.assert_awaited_once_with(
            unittest.mock.ANY, [SimpleNamespace(id="q1")], {"q1": "student answer"}
        )
        self.assertEqual(attempt.scores, scores)
        self.assertEqual(attempt.status, "completed")
        self.assertIsNone(attempt.check_id)
        self.assertIsNone(attempt.check_deadline)
        self.assertFalse(attempt.check_unavailable)
        self.assertEqual(final_session.execute.await_count, 1)
        finish_if_ready.assert_awaited_once()
        self.assertGreaterEqual(lock_user.await_count, 2)
        release_check.assert_not_awaited()

    async def test_unavailable_ai_releases_the_claim_and_reports_processed(self):
        attempt = checking_attempt(deadline=self.now)
        result, _, _, finish_if_ready, release_check = await self.run_worker(
            FakeSessionFactory(FakeSession(attempt=attempt)),
            score_error=CheckUnavailable("temporary outage"),
        )

        self.assertTrue(result)
        release_check.assert_awaited_once_with(
            self.user_id,
            self.version,
            unittest.mock.ANY,
            attempt.check_id,
        )
        finish_if_ready.assert_not_awaited()

    async def test_unexpected_ai_failure_releases_the_claim_and_reports_failure(self):
        attempt = checking_attempt(deadline=self.now)
        result, _, _, finish_if_ready, release_check = await self.run_worker(
            FakeSessionFactory(FakeSession(attempt=attempt)),
            score_error=RuntimeError("unexpected failure"),
        )

        self.assertFalse(result)
        release_check.assert_awaited_once_with(
            self.user_id,
            self.version,
            unittest.mock.ANY,
            attempt.check_id,
        )
        finish_if_ready.assert_not_awaited()

    async def test_cancelled_ai_check_is_requeued_then_cancellation_propagates(self):
        attempt = checking_attempt(deadline=self.now)
        release_check = AsyncMock()
        with (
            patch.object(worker, "utcnow", return_value=self.now),
            patch.object(worker, "lock_user", new_callable=AsyncMock),
            patch.object(worker, "get_questions", new_callable=AsyncMock, return_value=[]),
            patch.object(worker, "score_answers", new_callable=AsyncMock, side_effect=asyncio.CancelledError),
            patch.object(worker, "release_check", release_check),
            self.assertRaises(asyncio.CancelledError),
        ):
            await worker.process_diagnostic(
                self.user_id,
                FakeSessionFactory(FakeSession(attempt=attempt)),
                ai_client=object(),
                version=self.version,
            )

        release_check.assert_awaited_once_with(
            self.user_id,
            self.version,
            unittest.mock.ANY,
            attempt.check_id,
            requeue=True,
        )

    async def test_replaced_claim_cannot_overwrite_a_newer_result(self):
        attempt = checking_attempt(deadline=self.now)
        first_session = FakeSession(attempt=attempt)
        final_session = FakeSession(attempt=None)
        result, _, _, finish_if_ready, _ = await self.run_worker(
            FakeSessionFactory(first_session, final_session),
            score_result={"track-1": 1},
        )

        self.assertFalse(result)
        self.assertIsNone(attempt.scores)
        finish_if_ready.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
