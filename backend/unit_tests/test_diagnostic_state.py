import unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.diagnostic.models import Diagnostic


class DiagnosticStateTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 10, tzinfo=timezone.utc)
        self.claim_id = uuid4()
        self.attempt = Diagnostic(
            user_id=uuid4(), version=1, status="in_progress", current_question_id="q1",
            answers={"q1": "old"}, scores={"track": 2}, saved_at_ms=100,
            check_id=None, check_deadline=None, check_unavailable=False,
        )

    def test_equal_and_older_drafts_are_stale(self):
        self.assertTrue(self.attempt.is_old_draft(99))
        self.assertTrue(self.attempt.is_old_draft(100))
        self.assertFalse(self.attempt.is_old_draft(101))
        self.assertFalse(self.attempt.is_old_draft(None))

    def test_draft_updates_position_and_clears_unavailable(self):
        self.attempt.check_unavailable = True
        self.attempt.save_draft({"q2": "new"}, "q2", 101)
        self.assertEqual(self.attempt.answers, {"q2": "new"})
        self.assertEqual(self.attempt.current_question_id, "q2")
        self.assertEqual(self.attempt.saved_at_ms, 101)
        self.assertFalse(self.attempt.check_unavailable)

    def test_draft_without_clock_preserves_previous_clock(self):
        self.attempt.save_draft({}, "q1", None)
        self.assertEqual(self.attempt.saved_at_ms, 100)

    def test_skip_clears_claim_and_keeps_newer_clock(self):
        self.attempt.claim(self.claim_id, self.now)
        self.attempt.check_unavailable = True
        self.attempt.skip(90)
        self.assertEqual(self.attempt.status, "skipped")
        self.assertEqual(self.attempt.saved_at_ms, 100)
        self.assertEqual(self.attempt.answers, {"q1": "old"})
        self.assertIsNone(self.attempt.check_id)
        self.assertIsNone(self.attempt.check_deadline)
        self.assertFalse(self.attempt.check_unavailable)

    def test_restart_clears_answers_but_preserves_scores(self):
        self.attempt.status = "completed"
        self.attempt.restart("first", 120)
        self.assertEqual(self.attempt.status, "in_progress")
        self.assertEqual(self.attempt.current_question_id, "first")
        self.assertEqual(self.attempt.answers, {})
        self.assertEqual(self.attempt.scores, {"track": 2})
        self.assertEqual(self.attempt.saved_at_ms, 120)

    def test_queue_check_sets_snapshot_and_immediate_deadline(self):
        self.attempt.claim(self.claim_id, self.now + timedelta(seconds=10))
        self.attempt.queue_check({"q2": "new"}, "q2", self.now, 90)
        self.assertEqual(self.attempt.status, "checking")
        self.assertEqual(self.attempt.answers, {"q2": "new"})
        self.assertEqual(self.attempt.current_question_id, "q2")
        self.assertEqual(self.attempt.saved_at_ms, 100)
        self.assertIsNone(self.attempt.check_id)
        self.assertTrue(self.attempt.can_claim(self.now))

    def test_claim_requires_expired_checking_deadline(self):
        self.assertFalse(self.attempt.can_claim(self.now))
        self.attempt.status = "checking"
        self.assertFalse(self.attempt.can_claim(self.now))
        self.attempt.claim(self.claim_id, self.now + timedelta(seconds=1))
        self.assertFalse(self.attempt.can_claim(self.now))
        self.assertTrue(self.attempt.can_claim(self.now + timedelta(seconds=1)))

    def test_complete_releases_claim_and_replaces_scores(self):
        self.attempt.status = "checking"
        self.attempt.claim(self.claim_id, self.now)
        self.attempt.complete_check({"track": 3})
        self.assertEqual(self.attempt.status, "completed")
        self.assertEqual(self.attempt.scores, {"track": 3})
        self.assertIsNone(self.attempt.check_id)
        self.assertIsNone(self.attempt.check_deadline)
        self.assertFalse(self.attempt.check_unavailable)

    def test_failed_check_returns_to_editing_with_unavailable_flag(self):
        self.attempt.claim(self.claim_id, self.now)
        self.attempt.release_check(requeue=False, deadline=None)
        self.assertEqual(self.attempt.status, "in_progress")
        self.assertTrue(self.attempt.check_unavailable)
        self.assertIsNone(self.attempt.check_id)
        self.assertIsNone(self.attempt.check_deadline)

    def test_cancelled_check_is_requeued_without_unavailable_flag(self):
        self.attempt.claim(self.claim_id, self.now)
        self.attempt.release_check(requeue=True, deadline=self.now)
        self.assertEqual(self.attempt.status, "checking")
        self.assertTrue(self.attempt.can_claim(self.now))
        self.assertIsNone(self.attempt.check_id)
        self.assertFalse(self.attempt.check_unavailable)
