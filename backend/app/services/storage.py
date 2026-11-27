from __future__ import annotations

import re
from pathlib import Path

from ..db import NOTES_DIR, UPLOADS_DIR, ensure_data_dirs

_SAFE_NAME = re.compile(r"[^a-zA-Z0-9._-]+")


def note_file_path(note_id: int) -> Path:
    ensure_data_dirs()
    return NOTES_DIR / f"note-{note_id}.md"


def write_note_file(note_id: int, title: str, content: str) -> str:
    """Persist a note as Markdown inside gitignored data/notes."""
    path = note_file_path(note_id)
    body = f"# {title}\n\n{content}\n"
    path.write_text(body, encoding="utf-8")
    return str(path.as_posix())


def delete_note_file(relative_path: str | None) -> None:
    if not relative_path:
        return
    candidate = Path(relative_path)
    base = NOTES_DIR.resolve()
    resolved = candidate.resolve()
    if base in resolved.parents:
        resolved.unlink(missing_ok=True)


def safe_attachment_name(filename: str) -> str:
    cleaned = _SAFE_NAME.sub("_", Path(filename).name)
    return cleaned[:120] or "attachment"


def attachment_path(filename: str) -> Path:
    ensure_data_dirs()
    return UPLOADS_DIR / safe_attachment_name(filename)
