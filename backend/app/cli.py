from __future__ import annotations

import argparse
import asyncio

from .config import get_settings
from .db import SessionLocal, ensure_data_dirs
from .migrations import run_migrations
from .models import Note, NoteEmbedding
from .services import embeddings


async def reindex(*, force: bool = False) -> int:
    """Embed notes that were saved before AI was enabled.

    Returns the number of notes that could not be indexed.
    """
    settings = get_settings()
    if not embeddings.ai_available(settings):
        print("AI is disabled or no API key is set; nothing to do.")
        return 0

    ensure_data_dirs()
    run_migrations()

    db = SessionLocal()
    failures = 0
    try:
        indexed = {row[0] for row in db.query(NoteEmbedding.note_id).all()}
        for note in db.query(Note).order_by(Note.id).all():
            if not force and note.id in indexed:
                continue
            try:
                await embeddings.index_note(db, note, settings)
                print(f"indexed note {note.id}")
            except Exception as exc:
                failures += 1
                print(f"failed to index note {note.id}: {exc}")
    finally:
        db.close()

    print(f"done: {failures} failure(s)")
    return failures


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="pkm", description="Personal Knowledge Manager maintenance commands"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    reindex_parser = subparsers.add_parser(
        "reindex", help="generate embeddings for notes saved before AI was enabled"
    )
    reindex_parser.add_argument(
        "--force", action="store_true", help="re-embed every note, even indexed ones"
    )
    args = parser.parse_args()

    if args.command == "reindex":
        raise SystemExit(asyncio.run(reindex(force=args.force)))
