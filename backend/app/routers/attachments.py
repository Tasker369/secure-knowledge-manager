from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..services import audit, storage
from ..security import get_current_user, verify_csrf

router = APIRouter(
    prefix="/attachments",
    tags=["attachments"],
    dependencies=[Depends(get_current_user), Depends(verify_csrf)],
)


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_attachment(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    data = await file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File too large")

    path = storage.attachment_path(file.filename or "attachment")
    path.write_bytes(data)
    audit.log_event(
        db,
        "attachment.uploaded",
        settings,
        request=request,
        detail={"filename": path.name, "size": len(data)},
    )
    db.commit()
    return {"filename": path.name, "size": len(data)}


@router.get("/{filename}")
def download_attachment(filename: str) -> FileResponse:
    safe_name = storage.safe_attachment_name(filename)
    path = storage.attachment_path(safe_name)
    if not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attachment not found")
    return FileResponse(path, filename=safe_name)


@router.delete("/{filename}", status_code=status.HTTP_204_NO_CONTENT)
def delete_attachment(
    filename: str, request: Request, db: Session = Depends(get_db)
) -> None:
    safe_name = storage.safe_attachment_name(filename)
    path = storage.attachment_path(safe_name)
    if not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attachment not found")
    path.unlink()
    audit.log_event(
        db,
        "attachment.deleted",
        get_settings(),
        request=request,
        detail={"filename": safe_name},
    )
    db.commit()
