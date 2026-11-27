from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import Note
from ..schemas import SummaryRequest, SummaryResponse
from ..security import get_current_user, verify_csrf
from ..services import ai as ai_service

router = APIRouter(
    prefix="/ai",
    tags=["ai"],
    dependencies=[Depends(get_current_user), Depends(verify_csrf)],
)


def _get_note(db: Session, note_id: int) -> Note:
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Note not found")
    return note


@router.post("/summarize", response_model=SummaryResponse)
async def summarize(
    payload: SummaryRequest, db: Session = Depends(get_db)
) -> SummaryResponse:
    settings = get_settings()
    if not ai_service.ai_available(settings):
        return SummaryResponse(
            summary=None, detail="AI is disabled or no API key is configured"
        )
    note = _get_note(db, payload.note_id)
    summary = await ai_service.summarize(note.title, note.content, settings)
    return SummaryResponse(summary=summary)


@router.post("/suggest-tags", response_model=list[str])
async def suggest_tags(
    payload: SummaryRequest, db: Session = Depends(get_db)
) -> list[str]:
    settings = get_settings()
    if not ai_service.ai_available(settings):
        return []
    note = _get_note(db, payload.note_id)
    return await ai_service.suggest_tags(note.title, note.content, settings)
