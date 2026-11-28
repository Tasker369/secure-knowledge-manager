from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import engine, get_db
from ..models import Note, NoteEmbedding
from ..schemas import NoteSummary
from ..security import get_current_user
from ..services import embeddings

router = APIRouter(
    prefix="/search",
    tags=["search"],
    dependencies=[Depends(get_current_user)],
)


def _fts_available() -> bool:
    return engine.dialect.name == "sqlite"


@router.get("", response_model=list[NoteSummary])
def search(
    q: str = Query(min_length=1, max_length=200),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[NoteSummary]:
    """Full-text search using SQLite FTS5, with a LIKE fallback."""
    if _fts_available():
        safe_query = q.replace('"', "").strip()
        if safe_query:
            rows = db.execute(
                text(
                    """
                    SELECT n.id FROM notes_fts f
                    JOIN notes n ON n.id = f.rowid
                    WHERE notes_fts MATCH :query
                    ORDER BY bm25(notes_fts)
                    LIMIT :limit
                    """
                ),
                {"query": f'"{safe_query}"', "limit": limit},
            ).all()
            ids = [row[0] for row in rows]
            if ids:
                notes = db.query(Note).filter(Note.id.in_(ids)).all()
                by_id = {n.id: n for n in notes}
                return [NoteSummary.model_validate(by_id[i]) for i in ids if i in by_id]
            return []

    pattern = f"%{q}%"
    notes = (
        db.query(Note)
        .filter(Note.title.like(pattern) | Note.content.like(pattern))
        .limit(limit)
        .all()
    )
    return [NoteSummary.model_validate(n) for n in notes]


@router.get("/semantic", response_model=list[NoteSummary])
async def semantic_search(
    q: str = Query(min_length=1, max_length=500),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> list[NoteSummary]:
    """Vector search over indexed notes; requires AI to be enabled."""
    settings = get_settings()
    if not embeddings.ai_available(settings):
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Semantic search requires AI_ENABLED and an API key",
        )

    query_vector = await embeddings.embed(q, settings)
    if not query_vector:
        return []

    scored: list[tuple[float, int]] = []
    for record in db.query(NoteEmbedding).all():
        vector = embeddings.decode_vector(record.vector_json)
        score = embeddings.cosine_similarity(query_vector, vector)
        if score > 0:
            scored.append((score, record.note_id))

    scored.sort(reverse=True)
    ids = [note_id for _, note_id in scored[:limit]]
    if not ids:
        return []

    notes = db.query(Note).filter(Note.id.in_(ids)).all()
    by_id = {note.id: note for note in notes}
    return [NoteSummary.model_validate(by_id[i]) for i in ids if i in by_id]
