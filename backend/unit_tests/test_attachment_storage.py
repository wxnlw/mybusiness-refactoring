import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from fastapi import HTTPException

from app.accompaniment import storage
from app.accompaniment.storage import AttachmentStorage


class AttachmentStorageTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "private"
        self.storage = AttachmentStorage(self.root)
        self.db = SimpleNamespace(add=Mock(), flush=AsyncMock())

    def upload(self, name="report.pdf", content=b"%PDF-test"):
        return SimpleNamespace(filename=name, read=AsyncMock(side_effect=lambda size: content[:size]))

    async def assert_error(self, code, operation):
        with self.assertRaises(HTTPException) as raised:
            await operation
        self.assertEqual(raised.exception.status_code, 422)
        self.assertEqual(raised.exception.detail["code"], code)
        self.db.add.assert_not_called()
        self.db.flush.assert_not_awaited()
        self.assertFalse(self.root.exists())

    async def test_supported_formats_write_exact_bytes_and_metadata(self):
        for name, content, mime in (
            ("report.pdf", b"%PDF-example", "application/pdf"),
            ("photo.JPG", b"\xff\xd8\xffimage", "image/jpeg"),
            ("photo.jpeg", b"\xff\xd8\xffimage", "image/jpeg"),
            ("image.png", b"\x89PNG\r\n\x1a\nimage", "image/png"),
        ):
            with self.subTest(name=name):
                result = await self.storage.write_upload(self.db, self.upload(name, content))
                self.assertEqual((self.root / result.storage_key).read_bytes(), content)
                self.assertEqual((result.filename, result.content_type, result.size), (name, mime, len(content)))
                self.assertEqual(result.storage_key, result.id.hex)
                self.db.add.assert_called_with(result)
        self.assertEqual(self.db.flush.await_count, 4)

    async def test_missing_upload_does_not_read_configuration(self):
        with patch.object(storage, "get_settings", side_effect=AssertionError("unexpected settings")):
            self.assertIsNone(await AttachmentStorage().write_upload(self.db, None))
        self.db.add.assert_not_called()
        self.assertFalse(self.root.exists())

    async def test_unknown_extension_fails_before_reading_upload(self):
        upload = self.upload("program.exe")
        await self.assert_error("INVALID_ATTACHMENT_TYPE", self.storage.write_upload(self.db, upload))
        upload.read.assert_not_awaited()

    async def test_empty_file_is_rejected(self):
        await self.assert_error("INVALID_ATTACHMENT", self.storage.write_upload(self.db, self.upload(content=b"")))

    async def test_wrong_signature_is_rejected(self):
        await self.assert_error("INVALID_ATTACHMENT", self.storage.write_upload(self.db, self.upload(content=b"not-pdf")))

    async def test_file_exactly_at_limit_is_accepted(self):
        upload = self.upload(content=b"%PDF-abc")
        result = await self.storage.write_upload(self.db, upload, max_bytes=8)
        self.assertEqual(result.size, 8)
        upload.read.assert_awaited_once_with(9)

    async def test_file_one_byte_over_limit_is_rejected(self):
        upload = self.upload(content=b"%PDF-abcd")
        await self.assert_error("INVALID_ATTACHMENT", self.storage.write_upload(self.db, upload, max_bytes=8))
        upload.read.assert_awaited_once_with(9)

    async def test_client_path_is_removed_from_display_name(self):
        result = await self.storage.write_upload(self.db, self.upload("../folder/report.pdf"))
        self.assertEqual(result.filename, "report.pdf")
        self.assertEqual(self.storage.file_path(result).parent, self.root.resolve())

    async def test_display_name_is_limited_to_255_characters(self):
        name = "a" * 260 + ".pdf"
        result = await self.storage.write_upload(self.db, self.upload(name))
        self.assertEqual(result.filename, name[:255])

    def test_path_escape_is_rejected(self):
        with self.assertRaises(HTTPException) as raised:
            self.storage.file_path(SimpleNamespace(storage_key="../outside"))
        self.assertEqual(raised.exception.status_code, 404)
        self.assertEqual(raised.exception.detail["code"], "ATTACHMENT_NOT_FOUND")

    def test_safe_path_can_be_checked_even_before_file_exists(self):
        path = self.storage.file_path(SimpleNamespace(storage_key="0123456789"))
        self.assertEqual(path, self.root.resolve() / "0123456789")
        self.assertFalse(path.exists())
