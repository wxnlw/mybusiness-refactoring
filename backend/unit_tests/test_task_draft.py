"""Rules for independently saved draft text and attachments."""

import unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.accompaniment.models import TaskDraft


class TaskDraftTests(unittest.TestCase):
    def setUp(self):
        self.before = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.now = self.before + timedelta(seconds=1)
        self.attachment = uuid4()
        self.draft = TaskDraft(
            task_id=uuid4(),
            text="Old text",
            attachment_id=self.attachment,
            saved_at_ms=8000,
            file_saved_at_ms=7000,
            updated_at=self.before,
        )

    def test_new_text_updates_only_text_clock(self):
        self.draft.update_text("New text", 9000, self.now)
        self.assertEqual(self.draft.text, "New text")
        self.assertEqual(self.draft.saved_at_ms, 9000)
        self.assertEqual(self.draft.file_saved_at_ms, 7000)
        self.assertEqual(self.draft.attachment_id, self.attachment)
        self.assertEqual(self.draft.updated_at, self.now)

    def test_equal_or_older_text_is_ignored(self):
        for timestamp in (8000, 7999):
            with self.subTest(timestamp=timestamp):
                self.draft.update_text("Stale", timestamp, self.now)
                self.assertEqual(self.draft.text, "Old text")
                self.assertEqual(self.draft.updated_at, self.before)

    def test_none_text_leaves_draft_unchanged(self):
        self.draft.update_text(None, 9000, self.now)
        self.assertEqual(self.draft.saved_at_ms, 8000)
        self.assertEqual(self.draft.updated_at, self.before)

    def test_unversioned_text_is_applied_without_changing_clock(self):
        self.draft.update_text("", None, self.now)
        self.assertEqual(self.draft.text, "")
        self.assertEqual(self.draft.saved_at_ms, 8000)
        self.assertEqual(self.draft.updated_at, self.now)

    def test_attachment_uses_its_own_clock(self):
        replacement = uuid4()
        self.assertTrue(self.draft.accepts_file_update(7500))
        self.draft.update_attachment(replacement, 7500, self.now)
        self.assertEqual(self.draft.attachment_id, replacement)
        self.assertEqual(self.draft.file_saved_at_ms, 7500)
        self.assertEqual(self.draft.saved_at_ms, 8000)

    def test_equal_or_older_attachment_is_ignored(self):
        for timestamp in (7000, 6999):
            with self.subTest(timestamp=timestamp):
                self.assertFalse(self.draft.accepts_file_update(timestamp))
                self.draft.update_attachment(None, timestamp, self.now)
                self.assertEqual(self.draft.attachment_id, self.attachment)
                self.assertEqual(self.draft.updated_at, self.before)

    def test_unversioned_attachment_removal_keeps_clock(self):
        self.draft.update_attachment(None, None, self.now)
        self.assertIsNone(self.draft.attachment_id)
        self.assertEqual(self.draft.file_saved_at_ms, 7000)
        self.assertEqual(self.draft.updated_at, self.now)

    def test_clear_preserves_newer_clocks_independently(self):
        self.draft.clear_after_submission(7500, self.now)
        self.assertEqual(self.draft.text, "")
        self.assertIsNone(self.draft.attachment_id)
        self.assertEqual(self.draft.saved_at_ms, 8000)
        self.assertEqual(self.draft.file_saved_at_ms, 7500)
        self.assertEqual(self.draft.updated_at, self.now)

    def test_clear_initializes_missing_clocks(self):
        self.draft.saved_at_ms = self.draft.file_saved_at_ms = None
        self.draft.clear_after_submission(1000, self.now)
        self.assertEqual((self.draft.saved_at_ms, self.draft.file_saved_at_ms), (1000, 1000))

    def test_restore_keeps_existing_clocks(self):
        attachment = uuid4()
        self.draft.restore_submission("Revision", attachment, self.now)
        self.assertEqual(self.draft.text, "Revision")
        self.assertEqual(self.draft.attachment_id, attachment)
        self.assertEqual((self.draft.saved_at_ms, self.draft.file_saved_at_ms), (8000, 7000))
        self.assertEqual(self.draft.updated_at, self.now)
