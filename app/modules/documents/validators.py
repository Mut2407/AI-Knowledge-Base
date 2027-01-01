import hashlib
import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

from fastapi import UploadFile

from app.core.config import Settings
from app.modules.documents.models import DocumentFileType


class DocumentValidationError(Exception):
    """Lỗi dữ liệu upload chung (400)."""


class UnsupportedMediaTypeError(DocumentValidationError):
    """Định dạng hoặc nội dung MIME không khớp/không hỗ trợ (415)."""


class FileTooLargeError(DocumentValidationError):
    """Vượt giới hạn dung lượng upload (413)."""


EXTENSION_TO_TYPE: dict[str, DocumentFileType] = {
    ".pdf": DocumentFileType.PDF,
    ".docx": DocumentFileType.DOCX,
    ".txt": DocumentFileType.TXT,
    ".md": DocumentFileType.MD,
}

CANONICAL_MIME: dict[DocumentFileType, str] = {
    DocumentFileType.PDF: "application/pdf",
    DocumentFileType.DOCX: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    DocumentFileType.TXT: "text/plain; charset=utf-8",
    DocumentFileType.MD: "text/markdown; charset=utf-8",
}

ALLOWED_DECLARED_MIMES: dict[DocumentFileType, set[str]] = {
    DocumentFileType.PDF: {"application/pdf", "application/octet-stream"},
    DocumentFileType.DOCX: {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream",
    },
    DocumentFileType.TXT: {"text/plain", "application/octet-stream"},
    DocumentFileType.MD: {
        "text/markdown",
        "text/x-markdown",
        "text/plain",
        "application/octet-stream",
    },
}

_CHUNK_SIZE = 1024 * 1024  # 1 MB


@dataclass(frozen=True)
class ValidatedUpload:
    filename: str
    file_type: DocumentFileType
    mime_type: str
    file_size: int
    content_hash: str
    content: bytes


def sanitize_filename(raw_name: str | None) -> str:
    if not raw_name:
        raise DocumentValidationError("Thiếu tên tệp tải lên.")
    basename = raw_name.replace("\\", "/").rsplit("/", 1)[-1]
    cleaned = re.sub(r"[\x00-\x1f\x7f]", "", basename).strip()
    if not cleaned or cleaned in {".", ".."}:
        raise DocumentValidationError("Tên tệp không hợp lệ.")
    if len(cleaned) > 255:
        stem, dot, ext = cleaned.rpartition(".")
        cleaned = f"{stem[: 255 - len(ext) - 1]}.{ext}" if dot else cleaned[:255]
    return cleaned


def _normalize_declared_mime(raw_mime: str | None) -> str:
    if not raw_mime:
        return "application/octet-stream"
    return raw_mime.split(";", 1)[0].strip().lower() or "application/octet-stream"


def _validate_content_signature(
    data: bytes, file_type: DocumentFileType, settings: Settings
) -> None:
    if file_type == DocumentFileType.PDF:
        if not data.startswith(b"%PDF-"):
            raise UnsupportedMediaTypeError("Nội dung tệp không phải PDF hợp lệ.")
        return

    if file_type == DocumentFileType.DOCX:
        if not data.startswith(b"PK\x03\x04"):
            raise UnsupportedMediaTypeError("Nội dung tệp không phải DOCX hợp lệ.")
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                infos = zf.infolist()
                if len(infos) > settings.max_docx_entries:
                    raise DocumentValidationError("Tệp DOCX có quá nhiều thành phần bên trong.")
                total_uncompressed = sum(info.file_size for info in infos)
                if total_uncompressed > settings.max_docx_uncompressed_bytes:
                    raise FileTooLargeError("Dung lượng giải nén của DOCX vượt ngưỡng an toàn.")
                names = {info.filename for info in infos}
        except zipfile.BadZipFile as exc:
            raise UnsupportedMediaTypeError("Tệp DOCX bị hỏng hoặc không đúng cấu trúc ZIP.") from exc
        if "[Content_Types].xml" not in names or "word/document.xml" not in names:
            raise UnsupportedMediaTypeError("Tệp ZIP thiếu cấu trúc DOCX (word/document.xml).")
        return

    # TXT / MD
    if b"\x00" in data:
        raise UnsupportedMediaTypeError("Tệp văn bản chứa dữ liệu nhị phân không hợp lệ.")
    try:
        decoded = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UnsupportedMediaTypeError("Tệp TXT/MD bắt buộc mã hóa UTF-8 hợp lệ.") from exc
    if not decoded.strip():
        raise DocumentValidationError("Tệp văn bản không có nội dung.")


async def validate_and_read_upload(upload_file: UploadFile, settings: Settings) -> ValidatedUpload:
    filename = sanitize_filename(upload_file.filename)
    ext = Path(filename).suffix.lower()
    file_type = EXTENSION_TO_TYPE.get(ext)
    if file_type is None:
        raise UnsupportedMediaTypeError(
            f"Định dạng '{ext or '(không có đuôi)'}' không được hỗ trợ. Chỉ nhận PDF, DOCX, TXT, MD."
        )

    declared_mime = _normalize_declared_mime(upload_file.content_type)
    if declared_mime not in ALLOWED_DECLARED_MIMES[file_type]:
        raise UnsupportedMediaTypeError(
            f"Content-Type '{declared_mime}' không khớp định dạng {file_type.value}."
        )

    max_bytes = settings.max_file_size_bytes
    hasher = hashlib.sha256()
    chunks: list[bytes] = []
    total_size = 0

    while True:
        chunk = await upload_file.read(_CHUNK_SIZE)
        if not chunk:
            break
        total_size += len(chunk)
        if total_size > max_bytes:
            raise FileTooLargeError(f"Tệp vượt quá giới hạn {settings.max_file_size_mb} MB.")
        hasher.update(chunk)
        chunks.append(chunk)

    if total_size == 0:
        raise DocumentValidationError("Tệp tải lên rỗng (0 byte).")

    content = b"".join(chunks)
    _validate_content_signature(content, file_type, settings)

    return ValidatedUpload(
        filename=filename,
        file_type=file_type,
        mime_type=CANONICAL_MIME[file_type],
        file_size=total_size,
        content_hash=hasher.hexdigest(),
        content=content,
    )