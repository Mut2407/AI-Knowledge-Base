from pathlib import Path
from typing import Protocol
from uuid import UUID

from app.modules.documents.models import DocumentFileType


class StorageBackend(Protocol):
    """Giao tiếp lưu trữ trừu tượng để đổi sang S3/MinIO không phải sửa service."""

    def save(self, storage_key: str, data: bytes) -> None: ...
    def get_path(self, storage_key: str) -> Path: ...
    def exists(self, storage_key: str) -> bool: ...
    def delete(self, storage_key: str) -> None: ...


def build_storage_key(owner_id: UUID, document_id: UUID, file_type: DocumentFileType) -> str:
    ext = file_type.value.lower()
    return f"{owner_id}/{document_id}.{ext}"


class LocalStorageBackend:
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir.resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_safe(self, storage_key: str) -> Path:
        if not storage_key or storage_key.startswith(("/", "\\")):
            raise ValueError("storage_key không hợp lệ.")
        parts = Path(storage_key).parts
        if ".." in parts:
            raise ValueError("Phát hiện path traversal trong storage_key.")
        candidate = (self.base_dir / storage_key).resolve()
        if not candidate.is_relative_to(self.base_dir):
            raise ValueError("Đường dẫn lưu trữ vượt khỏi thư mục gốc.")
        return candidate

    def save(self, storage_key: str, data: bytes) -> None:
        path = self._resolve_safe(storage_key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def get_path(self, storage_key: str) -> Path:
        return self._resolve_safe(storage_key)

    def exists(self, storage_key: str) -> bool:
        return self._resolve_safe(storage_key).is_file()

    def delete(self, storage_key: str) -> None:
        self._resolve_safe(storage_key).unlink(missing_ok=True)