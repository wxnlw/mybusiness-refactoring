from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.accompaniment.models import AccompanimentAttachment
from app.config import get_settings
from app.errors import api_error


class AttachmentStorage:
    def __init__(self, directory: Path | None = None) -> None:
        self._directory = directory

    def _root_directory(self) -> Path:
        directory = self._directory if self._directory is not None else get_settings().private_upload_dir
        return Path(directory).resolve()

    async def write_upload(self, db: AsyncSession, upload, *, max_bytes: int = 10 * 1024 * 1024):
        if upload is None:
            return None
        suffix = Path(upload.filename or "").suffix.lower()
        types = {
            ".pdf": ("application/pdf", b"%PDF-"),
            ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
            ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
            ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
        }
        if suffix not in types:
            raise api_error(422, "INVALID_ATTACHMENT_TYPE", "Разрешены только PDF, JPG и PNG")
        content = await upload.read(max_bytes + 1)
        if not content or len(content) > max_bytes or not content.startswith(types[suffix][1]):
            raise api_error(
                422, "INVALID_ATTACHMENT", "Файл пуст, превышает 10 МБ или имеет неверный формат"
            )
        identifier = uuid4()
        storage_key = identifier.hex
        root = self._root_directory()
        root.mkdir(parents=True, exist_ok=True)
        (root / storage_key).write_bytes(content)
        attachment = AccompanimentAttachment(
            id=identifier,
            filename=Path(upload.filename or "attachment").name[:255],
            content_type=types[suffix][0],
            size=len(content),
            storage_key=storage_key,
            created_at=datetime.now(timezone.utc),
        )
        db.add(attachment)
        await db.flush()
        return attachment

    def file_path(self, attachment: AccompanimentAttachment) -> Path:
        root = self._root_directory()
        path = (root / attachment.storage_key).resolve()
        if path.parent != root:
            raise api_error(404, "ATTACHMENT_NOT_FOUND", "Файл не найден")
        return path
