"""Behavior-characterization tests for accompaniment submission handling."""

import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from fastapi import HTTPException

from app.accompaniment import service
from app.accompaniment.models import TaskDraft, TaskSubmission


class SubmitTaskTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.task = SimpleNamespace(id=uuid4(), status="todo", current_submission_id=None)
        self.draft = TaskDraft(
            task_id=self.task.id,
            text="Saved draft",
            attachment_id=uuid4(),
            updated_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            saved_at_ms=8000,
            file_saved_at_ms=7000,
        )

    def database(self, *, draft=None, next_number=None):
        db = SimpleNamespace(
            scalar=AsyncMock(side_effect=[None, next_number]),
            get=AsyncMock(return_value=draft),
            add=Mock(),
            flush=AsyncMock(),
        )

        async def assign_generated_id():
            for added in db.add.call_args_list:
                record = added.args[0]
                if isinstance(record, TaskSubmission) and record.id is None:
                    record.id = uuid4()

        db.flush.side_effect = assign_generated_id
        return db

    async def submit(self, db, **overrides):
        arguments = {
            "text_value": "Submitted answer",
            "request_key": "request-1",
            "file_action": "keep",
            "upload": None,
        }
        arguments.update(overrides)
        return await service.submit_task(db, self.task, **arguments)

    async def assert_error(self, expected_code, operation):
        with self.assertRaises(HTTPException) as raised:
            await operation
        self.assertEqual(raised.exception.status_code, 422 if expected_code in {
            "TEXT_REQUIRED",
            "FILE_REQUIRED",
            "UNEXPECTED_FILE",
            "INVALID_FILE_ACTION",
        } else 409)
        self.assertEqual(raised.exception.detail["code"], expected_code)

    async def test_same_request_key_and_text_returns_existing_submission(self):
        previous = SimpleNamespace(text="Submitted answer")
        db = SimpleNamespace(
            scalar=AsyncMock(return_value=previous),
            get=AsyncMock(),
            add=Mock(),
            flush=AsyncMock(),
        )

        result = await self.submit(db)

        self.assertIs(result, previous)
        db.get.assert_not_awaited()
        db.add.assert_not_called()
        db.flush.assert_not_awaited()

    async def test_reused_request_key_with_different_text_conflicts(self):
        previous = SimpleNamespace(text="Different answer")
        db = SimpleNamespace(
            scalar=AsyncMock(return_value=previous),
            get=AsyncMock(),
            add=Mock(),
            flush=AsyncMock(),
        )

        await self.assert_error("REQUEST_KEY_REUSED", self.submit(db))

        db.get.assert_not_awaited()
        db.add.assert_not_called()

    async def test_closed_task_rejects_submission_before_loading_draft(self):
        self.task.status = "submitted"
        db = self.database(draft=self.draft)

        await self.assert_error("TASK_NOT_SUBMITTABLE", self.submit(db))

        db.get.assert_not_awaited()

    async def test_blank_text_is_rejected_before_loading_draft(self):
        db = self.database(draft=self.draft)

        await self.assert_error("TEXT_REQUIRED", self.submit(db, text_value="  "))

        db.get.assert_not_awaited()

    async def test_unknown_file_action_is_rejected(self):
        db = self.database(draft=self.draft)

        await self.assert_error("INVALID_FILE_ACTION", self.submit(db, file_action="copy"))

        db.flush.assert_not_awaited()

    async def test_replace_requires_a_file(self):
        db = self.database(draft=self.draft)

        await self.assert_error("FILE_REQUIRED", self.submit(db, file_action="replace"))

        db.flush.assert_not_awaited()

    async def test_keep_rejects_an_unexpected_file(self):
        db = self.database(draft=self.draft)
        upload = object()

        await self.assert_error("INVALID_FILE_ACTION", self.submit(db, upload=upload))

        db.flush.assert_not_awaited()

    async def test_remove_rejects_an_unexpected_file(self):
        db = self.database(draft=self.draft)
        upload = object()

        await self.assert_error(
            "UNEXPECTED_FILE", self.submit(db, file_action="remove", upload=upload)
        )

        db.flush.assert_not_awaited()

    async def test_keep_copies_draft_attachment_and_resets_draft(self):
        attachment_id = self.draft.attachment_id
        db = self.database(draft=self.draft, next_number=2)

        result = await self.submit(db, saved_at_ms=9000)

        self.assertEqual(result.number, 3)
        self.assertEqual(result.attachment_id, attachment_id)
        self.assertEqual(result.text, "Submitted answer")
        self.assertEqual(result.status, "submitted")
        self.assertEqual(self.task.status, "submitted")
        self.assertIsNotNone(result.id)
        self.assertEqual(self.task.current_submission_id, result.id)
        self.assertEqual(self.draft.text, "")
        self.assertIsNone(self.draft.attachment_id)
        self.assertEqual(self.draft.saved_at_ms, 9000)
        self.assertEqual(self.draft.file_saved_at_ms, 9000)
        db.flush.assert_awaited()
        number_query = db.scalar.await_args_list[1].args[0].compile()
        self.assertEqual(list(number_query.params.values()), [self.task.id])

    async def test_replace_links_new_attachment_and_resets_draft(self):
        replacement = SimpleNamespace(id=uuid4())
        upload = object()
        db = self.database(draft=self.draft)

        with patch.object(service, "write_upload", new=AsyncMock(return_value=replacement)) as write:
            result = await self.submit(db, file_action="replace", upload=upload)

        write.assert_awaited_once_with(db, upload)
        self.assertEqual(result.attachment_id, replacement.id)
        self.assertIsNone(self.draft.attachment_id)
        self.assertEqual(self.draft.text, "")

    async def test_remove_submits_without_an_attachment(self):
        db = self.database(draft=self.draft)

        result = await self.submit(db, file_action="remove")

        self.assertIsNone(result.attachment_id)
        self.assertIsNone(self.draft.attachment_id)

    async def test_missing_draft_is_created_and_cleared_after_submission(self):
        db = self.database(draft=None)

        result = await self.submit(db, saved_at_ms=12000)

        self.assertIsNone(result.attachment_id)
        created_drafts = [
            call.args[0] for call in db.add.call_args_list if isinstance(call.args[0], TaskDraft)
        ]
        self.assertEqual(len(created_drafts), 1)
        self.assertEqual(created_drafts[0].task_id, self.task.id)
        self.assertEqual(created_drafts[0].text, "")
        self.assertIsNone(created_drafts[0].attachment_id)
        self.assertEqual(created_drafts[0].saved_at_ms, 12000)
        self.assertEqual(created_drafts[0].file_saved_at_ms, 12000)

    async def test_existing_later_draft_timestamps_are_not_moved_backwards(self):
        db = self.database(draft=self.draft, next_number=None)

        await self.submit(db, saved_at_ms=5000)

        self.assertEqual(self.draft.saved_at_ms, 8000)
        self.assertEqual(self.draft.file_saved_at_ms, 7000)

    async def test_missing_client_timestamp_uses_server_clock(self):
        db = self.database(draft=self.draft)

        with patch.object(service, "time_ns", return_value=9_500_000_000):
            await self.submit(db)

        self.assertEqual(self.draft.saved_at_ms, 9500)
        self.assertEqual(self.draft.file_saved_at_ms, 9500)

    async def test_zero_client_timestamp_uses_server_clock(self):
        db = self.database(draft=self.draft)

        with patch.object(service, "time_ns", return_value=9_500_000_000):
            await self.submit(db, saved_at_ms=0)

        self.assertEqual(self.draft.saved_at_ms, 9500)
        self.assertEqual(self.draft.file_saved_at_ms, 9500)

    async def test_submission_is_added_and_flushed_before_return(self):
        db = self.database(draft=self.draft, next_number=4)

        result = await self.submit(db, text_value="  Final answer  ")

        self.assertIsInstance(result, TaskSubmission)
        self.assertEqual(result.number, 5)
        self.assertEqual(result.text, "Final answer")
        self.assertEqual(result.request_key, "request-1")
        db.add.assert_any_call(result)
        self.assertEqual(db.flush.await_count, 2)

    async def test_current_draft_replacement_requires_a_file(self):
        db = self.database(draft=self.draft)

        await self.assert_error(
            "FILE_REQUIRED",
            service.replace_draft(
                db, self.task, text_value=None, file_action="replace", upload=None,
                saved_at_ms=9000,
            ),
        )
        db.flush.assert_not_awaited()

    async def test_old_draft_replacement_keeps_the_existing_attachment(self):
        db = self.database(draft=self.draft)
        attachment_id = self.draft.attachment_id

        result = await service.replace_draft(
            db, self.task, text_value=None, file_action="replace", upload=None,
            saved_at_ms=6000,
        )

        self.assertEqual(result.attachment_id, attachment_id)
        self.assertEqual(result.file_saved_at_ms, 7000)

    async def test_current_draft_replacement_links_the_uploaded_file(self):
        db = self.database(draft=self.draft)
        upload = object()
        replacement = SimpleNamespace(id=uuid4())

        with patch.object(service, "write_upload", new=AsyncMock(return_value=replacement)) as write:
            result = await service.replace_draft(
                db, self.task, text_value=None, file_action="replace", upload=upload,
                saved_at_ms=9000,
            )

        write.assert_awaited_once_with(db, upload)
        self.assertEqual(result.attachment_id, replacement.id)
        self.assertEqual(result.file_saved_at_ms, 9000)


if __name__ == "__main__":
    unittest.main()
