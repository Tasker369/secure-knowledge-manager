from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import Note, NoteEmbedding, Tag
from ..schemas import NoteCreate, NoteOut, NoteSummary, NoteUpdate
from ..security import get_current_user, verify_csrf
from ..services import audit, embeddings, storage

router = APIRouter(
    prefix="/notes",
    tags=["notes"],
    dependencies=[Depends(get_current_user), Depends(verify_csrf)],
)


def _get_tags(db: Session, names: list[str]) -> list[Tag]:
    tags: list[Tag] = []
    for raw in names:
        name = raw.strip().lower()
        if not name:
            continue
        tag = db.query(Tag).filter(Tag.name == name).first()
        if not tag:
            tag = Tag(name=name)
            db.add(tag)
            db.flush()
        if tag not in tags:
            tags.append(tag)
    return tags


def _note_out(note: Note) -> NoteOut:
    return NoteOut.model_validate(note)


@router.post("", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
async def create_note(
    payload: NoteCreate, request: Request, db: Session = Depends(get_db)
) -> NoteOut:
    settings = get_settings()
    note = Note(title=payload.title.strip(), content=payload.content)
    note.tags = _get_tags(db, payload.tags)
    db.add(note)
    db.flush()
    note.file_path = storage.write_note_file(note.id, note.title, note.content)
    audit.log_event(
        db,
        "note.created",
        settings,
        request=request,
        target_id=note.id,
        detail={"tag_count": len(note.tags)},
    )
    db.commit()
    db.refresh(note)
    await embeddings.index_note(db, note, settings)
    return _note_out(note)


@router.get("", response_model=list[NoteSummary])
def list_notes(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    tag: str | None = None,
    db: Session = Depends(get_db),
) -> list[NoteSummary]:
    query = db.query(Note)
    if tag:
        query = query.join(Note.tags).filter(Tag.name == tag.strip().lower())
    notes = query.order_by(Note.updated_at.desc()).offset(skip).limit(limit).all()
    return [NoteSummary.model_validate(n) for n in notes]


@router.get("/{note_id}", response_model=NoteOut)
def get_note(note_id: int, db: Session = Depends(get_db)) -> NoteOut:
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Note not found")
    return _note_out(note)


@router.put("/{note_id}", response_model=NoteOut)
async def update_note(
    note_id: int,
    payload: NoteUpdate,
    request: Request,
    db: Session = Depends(get_db),
) -> NoteOut:
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Note not found")

    if payload.title is not None:
        note.title = payload.title.strip()
    if payload.content is not None:
        note.content = payload.content
    if payload.tags is not None:
        note.tags = _get_tags(db, payload.tags)

    note.file_path = storage.write_note_file(note.id, note.title, note.content)
    audit.log_event(
        db,
        "note.updated",
        get_settings(),
        request=request,
        target_id=note.id,
        detail={"tag_count": len(note.tags)},
    )
    db.commit()
    db.refresh(note)
    await embeddings.index_note(db, note, get_settings())
    return _note_out(note)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(
    note_id: int, request: Request, db: Session = Depends(get_db)
) -> None:
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Note not found")
    storage.delete_note_file(note.file_path)
    db.query(NoteEmbedding).filter(NoteEmbedding.note_id == note_id).delete()
    audit.log_event(
        db, "note.deleted", get_settings(), request=request, target_id=note_id
    )
    db.delete(note)
    db.commit()


@router.get("/search/quick", response_model=list[NoteSummary])
def quick_search(
    q: str = Query(min_length=1, max_length=200),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[NoteSummary]:
    pattern = f"%{q}%"
    notes = (
        db.query(Note)
        .filter(or_(Note.title.like(pattern), Note.content.like(pattern)))
        .order_by(Note.updated_at.desc())
        .limit(limit)
        .all()
    )
    return [NoteSummary.model_validate(n) for n in notes]
