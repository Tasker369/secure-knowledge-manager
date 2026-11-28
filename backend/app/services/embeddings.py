from __future__ import annotations

import json
import math

import httpx

from sqlalchemy.orm import Session

from ..config import Settings
from ..models import Note, NoteEmbedding
from .ai import ai_available

EMBEDDINGS_URL = "https://api.openai.com/v1/embeddings"


async def embed(text: str, settings: Settings) -> list[float] | None:
    if not ai_available(settings):
        return None
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.openai_embedding_model,
        "input": text[:8000],
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(EMBEDDINGS_URL, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()["data"]
        return [float(v) for v in data[0]["embedding"]]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


async def index_note(db: Session, note: Note, settings: Settings) -> list[float] | None:
    """Store an embedding for a note when AI is enabled."""
    if not ai_available(settings):
        return None
    vector = await embed(f"{note.title}\n{note.content}", settings)
    if not vector:
        return None
    record = db.get(NoteEmbedding, note.id)
    if record:
        record.vector_json = json.dumps(vector)
        record.model = settings.openai_embedding_model
    else:
        db.add(
            NoteEmbedding(
                note_id=note.id,
                vector_json=json.dumps(vector),
                model=settings.openai_embedding_model,
            )
        )
    db.commit()
    return vector


def decode_vector(vector_json: str) -> list[float]:
    try:
        value = json.loads(vector_json)
    except (ValueError, TypeError):
        return []
    if not isinstance(value, list):
        return []
    return [float(v) for v in value]
