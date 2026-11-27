from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..db import engine, get_db
from ..schemas import NoteSummary
from ..security import get_current_user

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
                from ..models import Note

                notes = db.query(Note).filter(Note.id.in_(ids)).all()
                by_id = {n.id: n for n in notes}
                return [NoteSummary.model_validate(by_id[i]) for i in ids if i in by_id]
            return []

    from ..models import Note

    pattern = f"%{q}%"
    notes = (
        db.query(Note)
        .filter(Note.title.like(pattern) | Note.content.like(pattern))
        .limit(limit)
        .all()
    )
    return [NoteSummary.model_validate(n) for n in notes]
