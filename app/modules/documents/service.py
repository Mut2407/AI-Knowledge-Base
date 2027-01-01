from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.modules.documents.models import (
    ALLOWED_STATUS_TRANSITIONS,
    Document,
    DocumentFileType,
    DocumentStatus,
)
from app.modules.documents.schemas import DocumentMetadataUpdate
from app.modules.documents.storage import StorageBackend, build_storage_key
from app.modules.documents.validators import ValidatedUpload

logger = get_logger(__name__)


class DocumentNotFoundError(Exception):
    """Không tìm thấy tài liệu trong phạm vi quyền người dùng."""


class DuplicateDocumentError(Exception):
    """Người dùng đã tải lên tài liệu có cùng SHA-256."""

    def __init__(self, message: str, existing_id: UUID | None = None) -> None:
        super().__init__(message)
        self.existing_id = existing_id


class InvalidStatusTransitionError(Exception):
    """Chuyển trạng thái tài liệu không hợp lệ."""


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class DocumentService:
    def __init__(self, db: Session, storage: StorageBackend) -> None:
        self.db = db
        self.storage = storage

    def create_document(self, owner_id: UUID, validated: ValidatedUpload) -> Document:
        existing = self.db.scalar(
            select(Document).where(
                Document.owner_id == owner_id,
                Document.content_hash == validated.content_hash,
            )
        )
        if existing is not None:
            raise DuplicateDocumentError(
                f"Tài liệu trùng nội dung với '{existing.filename}' (id={existing.id}).",
                existing_id=existing.id,
            )

        doc_id = uuid4()
        storage_key = build_storage_key(owner_id, doc_id, validated.file_type)
        self.storage.save(storage_key, validated.content)

        doc = Document(
            id=doc_id,
            owner_id=owner_id,
            filename=validated.filename,
            title=None,
            description=None,
            tags=[],
            storage_key=storage_key,
            file_type=validated.file_type.value,
            mime_type=validated.mime_type,
            file_size=validated.file_size,
            content_hash=validated.content_hash,
            status=DocumentStatus.UPLOADED.value,
        )

        try:
            self.db.add(doc)
            self.db.commit()
            self.db.refresh(doc)
        except IntegrityError as exc:
            self.db.rollback()
            self._safe_cleanup_file(storage_key)
            raise DuplicateDocumentError("Tài liệu trùng nội dung đã tồn tại.") from exc
        except Exception:
            self.db.rollback()
            self._safe_cleanup_file(storage_key)
            raise

        logger.info(
            "document_uploaded",
            extra={
                "extra_fields": {
                    "document_id": str(doc.id),
                    "owner_id": str(owner_id),
                    "file_type": doc.file_type,
                    "file_size": doc.file_size,
                }
            },
        )
        return doc

    def list_documents(
        self,
        owner_id: UUID,
        status: DocumentStatus | None = None,
        file_type: DocumentFileType | None = None,
        q: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Document], int]:
        filters = [Document.owner_id == owner_id]
        if status is not None:
            filters.append(Document.status == status.value)
        if file_type is not None:
            filters.append(Document.file_type == file_type.value)
        if q and q.strip():
            pattern = f"%{_escape_like(q.strip())}%"
            filters.append(
                or_(
                    Document.filename.ilike(pattern, escape="\\"),
                    Document.title.ilike(pattern, escape="\\"),
                )
            )

        total = int(self.db.scalar(select(func.count(Document.id)).where(*filters)) or 0)
        items = list(
            self.db.scalars(
                select(Document)
                .where(*filters)
                .order_by(Document.created_at.desc(), Document.id.desc())
                .limit(limit)
                .offset(offset)
            ).all()
        )
        return items, total

    def get_document(self, owner_id: UUID, document_id: UUID) -> Document:
        doc = self.db.scalar(
            select(Document).where(Document.id == document_id, Document.owner_id == owner_id)
        )
        if doc is None:
            raise DocumentNotFoundError("Không tìm thấy tài liệu.")
        return doc

    def update_metadata(
        self, owner_id: UUID, document_id: UUID, payload: DocumentMetadataUpdate
    ) -> Document:
        doc = self.get_document(owner_id, document_id)
        fields_set = payload.model_fields_set

        if "title" in fields_set:
            doc.title = payload.title
        if "description" in fields_set:
            doc.description = payload.description
        if "tags" in fields_set:
            doc.tags = payload.tags if payload.tags is not None else []

        self.db.commit()
        self.db.refresh(doc)
        return doc

    def delete_document(self, owner_id: UUID, document_id: UUID) -> None:
        doc = self.get_document(owner_id, document_id)
        storage_key = doc.storage_key

        self.db.delete(doc)
        self.db.commit()
        self._safe_cleanup_file(storage_key)

        logger.info(
            "document_deleted",
            extra={"extra_fields": {"document_id": str(document_id), "owner_id": str(owner_id)}},
        )

    def prepare_download(self, owner_id: UUID, document_id: UUID) -> tuple[Document, Path]:
        doc = self.get_document(owner_id, document_id)
        file_path = self.storage.get_path(doc.storage_key)
        if not file_path.is_file():
            logger.error(
                "document_storage_missing",
                extra={"extra_fields": {"document_id": str(document_id), "storage_key": doc.storage_key}},
            )
            raise FileNotFoundError("Không tìm thấy tệp vật lý của tài liệu.")
        return doc, file_path

    def transition_status(
        self,
        owner_id: UUID,
        document_id: UUID,
        target_status: DocumentStatus,
        error_message: str | None = None,
    ) -> Document:
        doc = self.get_document(owner_id, document_id)
        current = DocumentStatus(doc.status)
        if target_status not in ALLOWED_STATUS_TRANSITIONS[current]:
            raise InvalidStatusTransitionError(
                f"Không thể chuyển trạng thái từ '{current.value}' sang '{target_status.value}'."
            )
        doc.status = target_status.value
        doc.error_message = error_message if target_status == DocumentStatus.FAILED else None
        self.db.commit()
        self.db.refresh(doc)
        return doc

    def _safe_cleanup_file(self, storage_key: str) -> None:
        try:
            self.storage.delete(storage_key)
        except OSError:
            logger.exception(
                "document_storage_cleanup_failed",
                extra={"extra_fields": {"storage_key": storage_key}},
            )