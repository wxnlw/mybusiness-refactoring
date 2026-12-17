"""Exercise the download handler with a temporary file and mocked database/services."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient

from app.accompaniment import router
from app.accompaniment.models import TaskDraft, TaskSubmission
from app.accompaniment.storage import AttachmentStorage
from app.errors import api_error


class Transaction:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class AttachmentAccessTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.attachment = SimpleNamespace(
            id=uuid4(), storage_key="stored", filename="report.pdf", content_type="application/pdf"
        )
        (self.root / "stored").write_bytes(b"%PDF-example")
        self.submission = SimpleNamespace(task_id=uuid4())
        self.draft = SimpleNamespace(task_id=uuid4())
        self.actor = SimpleNamespace(role="student")
        self.project = SimpleNamespace(id=uuid4())
        self.item = object()
        self.db = SimpleNamespace(
            begin=Mock(return_value=Transaction()),
            get=AsyncMock(return_value=self.attachment),
            scalar=AsyncMock(side_effect=[self.submission, None]),
        )
        self.service = SimpleNamespace(
            get_task=AsyncMock(return_value=self.item),
            task_project=AsyncMock(return_value=self.project),
            get_project=AsyncMock(return_value=self.project),
            file_path=Mock(side_effect=AttachmentStorage(self.root).file_path),
        )
        patcher = patch.object(router, "service", self.service)
        patcher.start()
        self.addCleanup(patcher.stop)

    def sources(self, submission, draft):
        self.db.scalar.side_effect = [submission, draft]

    async def download(self):
        return await router.download_attachment(self.attachment.id, self.actor, self.db)

    async def assert_missing(self):
        with self.assertRaises(HTTPException) as raised:
            await self.download()
        self.assertEqual(raised.exception.status_code, 404)
        self.assertEqual(raised.exception.detail["code"], "ATTACHMENT_NOT_FOUND")

    async def response_body(self):
        response = await self.download()

        async def app(scope, receive, send):
            await response(scope, receive, send)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            return await client.get("/")

    async def test_missing_attachment_skips_source_queries(self):
        self.db.get.return_value = None
        await self.assert_missing()
        self.db.scalar.assert_not_awaited()
        self.service.get_task.assert_not_awaited()

    async def test_orphan_attachment_skips_project_lookup(self):
        self.sources(None, None)
        await self.assert_missing()
        self.service.get_task.assert_not_awaited()
        self.service.file_path.assert_not_called()
        entities = [
            call.args[0].column_descriptions[0]["entity"] for call in self.db.scalar.await_args_list
        ]
        self.assertEqual(entities, [TaskSubmission, TaskDraft])

    async def test_student_can_download_draft(self):
        self.sources(None, self.draft)
        response = await self.response_body()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"%PDF-example")
        self.service.get_task.assert_awaited_once_with(self.db, self.draft.task_id)

    async def test_teacher_cannot_download_draft(self):
        self.actor.role = "teacher"
        self.sources(None, self.draft)
        await self.assert_missing()
        self.service.get_project.assert_awaited_once_with(self.db, self.actor, self.project.id)
        self.service.file_path.assert_not_called()

    async def test_other_role_cannot_download_draft(self):
        self.actor.role = "other"
        self.sources(None, self.draft)
        await self.assert_missing()
        self.service.file_path.assert_not_called()

    async def test_student_can_download_submission_with_private_headers(self):
        response = await self.response_body()
        self.assertEqual(response.content, b"%PDF-example")
        self.assertEqual(response.headers["content-type"], "application/pdf")
        self.assertIn("report.pdf", response.headers["content-disposition"])
        self.assertEqual(response.headers["cache-control"], "private, no-store")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")

    async def test_teacher_can_download_submission(self):
        self.actor.role = "teacher"
        response = await self.response_body()
        self.assertEqual(response.status_code, 200)
        self.service.get_task.assert_awaited_once_with(self.db, self.submission.task_id)

    async def test_submission_has_priority_over_different_draft(self):
        self.actor.role = "teacher"
        self.sources(self.submission, self.draft)
        response = await self.response_body()
        self.assertEqual(response.status_code, 200)
        self.service.get_task.assert_awaited_once_with(self.db, self.submission.task_id)

    async def test_other_role_with_submission_depends_on_project_access(self):
        self.actor.role = "other"
        response = await self.download()
        self.assertEqual(response.path, self.root / "stored")
        self.service.get_project.assert_awaited_once_with(self.db, self.actor, self.project.id)

    async def test_missing_physical_file_returns_404(self):
        (self.root / "stored").unlink()
        await self.assert_missing()
        self.service.file_path.assert_called_once_with(self.attachment)

    async def test_project_denial_precedes_path_lookup(self):
        self.service.get_project.side_effect = api_error(
            404, "PROJECT_NOT_FOUND", "Проект не найден"
        )
        with self.assertRaises(HTTPException) as raised:
            await self.download()
        self.assertEqual(raised.exception.detail["code"], "PROJECT_NOT_FOUND")
        self.service.get_task.assert_awaited_once_with(self.db, self.submission.task_id)
        self.service.file_path.assert_not_called()

    async def test_task_lookup_failure_precedes_project_and_path(self):
        self.service.get_task.side_effect = api_error(404, "TASK_NOT_FOUND", "Задача не найдена")
        with self.assertRaises(HTTPException) as raised:
            await self.download()
        self.assertEqual(raised.exception.detail["code"], "TASK_NOT_FOUND")
        self.service.task_project.assert_not_awaited()
        self.service.get_project.assert_not_awaited()
        self.service.file_path.assert_not_called()
