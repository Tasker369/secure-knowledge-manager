from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from ..config import get_settings
from ..security import get_current_user, verify_csrf
from ..services import storage

router = APIRouter(
    prefix="/attachments",
    tags=["attachments"],
    dependencies=[Depends(get_current_user), Depends(verify_csrf)],
)


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_attachment(file: UploadFile = File(...)) -> dict:
    settings = get_settings()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    data = await file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File too large")

    path = storage.attachment_path(file.filename or "attachment")
    path.write_bytes(data)
    return {"filename": path.name, "size": len(data)}


@router.get("/{filename}")
def download_attachment(filename: str) -> FileResponse:
    safe_name = storage.safe_attachment_name(filename)
    path = storage.attachment_path(safe_name)
    if not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attachment not found")
    return FileResponse(path, filename=safe_name)


@router.delete("/{filename}", status_code=status.HTTP_204_NO_CONTENT)
def delete_attachment(filename: str) -> None:
    safe_name = storage.safe_attachment_name(filename)
    path = storage.attachment_path(safe_name)
    if not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attachment not found")
    path.unlink()
