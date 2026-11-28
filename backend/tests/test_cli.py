from __future__ import annotations

import asyncio

from app.cli import reindex
from app.config import get_settings
from app.db import SessionLocal
from app.models import Note, NoteEmbedding
from app.services import embeddings


def test_reindex_backfills_notes_saved_before_ai_was_enabled(monkeypatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "ai_enabled", True)
    monkeypatch.setattr(settings, "openai_api_key", "test-key")  # pragma: allowlist secret

    async def fake_embed(text: str, settings) -> list[float]:
        return [1.0, 0.0]

    monkeypatch.setattr(embeddings, "embed", fake_embed)

    db = SessionLocal()
    note = Note(title="Old note", content="old body")
    db.add(note)
    db.commit()
    note_id = note.id
    db.close()

    try:
        assert asyncio.run(reindex()) == 0
        db = SessionLocal()
        record = db.get(NoteEmbedding, note_id)
        assert record is not None
        db.delete(record)
        db.query(Note).filter(Note.id == note_id).delete()
        db.commit()
        db.close()
    finally:
        # Keep the shared test database tidy even if an assertion fails.
        db = SessionLocal()
        db.query(NoteEmbedding).filter(NoteEmbedding.note_id == note_id).delete()
        db.query(Note).filter(Note.id == note_id).delete()
        db.commit()
        db.close()
