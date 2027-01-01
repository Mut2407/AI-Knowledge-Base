import re
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import FileResponse

from app.api.dependencies import get_current_user, get_document_service
from app.core.config import Settings, get_settings
from app.modules.auth.models import User
from app.modules.documents.models import DocumentFileType, DocumentStatus
from app.modules.documents.schemas import (
    BatchUploadItemResult,
    BatchUploadResponse,
    DocumentListResponse,
    DocumentMetadataUpdate,
    DocumentResponse,
)
from app.modules.documents.service import (
    DocumentNotFoundError,
    DocumentService,
    DuplicateDocumentError,
)
from app.modules.documents.validators import (
    DocumentValidationError,
    FileTooLargeError,
    UnsupportedMediaTypeError,
    validate_and_read_upload,
)

router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])


def _build_content_disposition(filename: str) -> str:
    ascii_fallback = re.sub(r'[^\x20-\x7E]|["\\;]', "_", filename)
    encoded = quote(filename, safe="")
    return f'attachment; filename="{ascii_fallback}"; filename*=UTF-8\'\'{encoded}'


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
    settings: Settings = Depends(get_settings),
) -> DocumentResponse:
    try:
        validated = await validate_and_read_upload(file, settings)
        doc = service.create_document(current_user.id, validated)
        return DocumentResponse.model_validate(doc)
    except UnsupportedMediaTypeError as exc:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc)) from exc
    except FileTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(exc)
        ) from exc
    except DocumentValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except DuplicateDocumentError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    finally:
        await file.close()


@router.post("/batch", response_model=BatchUploadResponse, status_code=status.HTTP_207_MULTI_STATUS)
async def upload_documents_batch(
    files: list[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
    settings: Settings = Depends(get_settings),
) -> BatchUploadResponse:
    if len(files) > settings.max_files_per_upload:
        for f in files:
            await f.close()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Vượt quá giới hạn {settings.max_files_per_upload} tệp mỗi lần tải lên.",
        )

    results: list[BatchUploadItemResult] = []
    succeeded = 0
    failed = 0

    for file in files:
        raw_name = file.filename or "(unnamed)"
        try:
            validated = await validate_and_read_upload(file, settings)
            doc = service.create_document(current_user.id, validated)
            results.append(
                BatchUploadItemResult(
                    filename=doc.filename,
                    status="uploaded",
                    document=DocumentResponse.model_validate(doc),
                )
            )
            succeeded += 1
        except (DocumentValidationError, DuplicateDocumentError) as exc:
            results.append(BatchUploadItemResult(filename=raw_name, status="error", error=str(exc)))
            failed += 1
        finally:
            await file.close()

    return BatchUploadResponse(
        total=len(files), succeeded=succeeded, failed=failed, results=results
    )


@router.get("", response_model=DocumentListResponse)
def list_documents(
    status_filter: DocumentStatus | None = Query(default=None, alias="status"),
    file_type: DocumentFileType | None = Query(default=None),
    q: str | None = Query(default=None, max_length=255),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> DocumentListResponse:
    items, total = service.list_documents(
        owner_id=current_user.id,
        status=status_filter,
        file_type=file_type,
        q=q,
        limit=limit,
        offset=offset,
    )
    return DocumentListResponse(
        items=[DocumentResponse.model_validate(doc) for doc in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> DocumentResponse:
    try:
        doc = service.get_document(current_user.id, document_id)
        return DocumentResponse.model_validate(doc)
    except DocumentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/{document_id}/download")
def download_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> FileResponse:
    try:
        doc, file_path = service.prepare_download(current_user.id, document_id)
    except DocumentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return FileResponse(
        path=file_path,
        media_type=doc.mime_type,
        headers={
            "Content-Disposition": _build_content_disposition(doc.filename),
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.patch("/{document_id}", response_model=DocumentResponse)
def update_document_metadata(
    document_id: UUID,
    payload: DocumentMetadataUpdate,
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> DocumentResponse:
    try:
        doc = service.update_metadata(current_user.id, document_id, payload)
        return DocumentResponse.model_validate(doc)
    except DocumentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> Response:
    try:
        service.delete_document(current_user.id, document_id)
    except DocumentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)