from __future__ import annotations

import json
import re

import httpx

from ..config import Settings

API_URL = "https://api.openai.com/v1/chat/completions"


def ai_available(settings: Settings) -> bool:
    return bool(settings.ai_enabled and settings.openai_api_key)


async def _complete(prompt: str, settings: Settings) -> str | None:
    if not ai_available(settings):
        return None
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.openai_model,
        "messages": [
            {
                "role": "system",
                "content": "You help organize personal notes. Be concise.",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(API_URL, headers=headers, json=payload)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()


async def summarize(title: str, content: str, settings: Settings) -> str | None:
    prompt = f"Summarize this note in at most 4 bullet points.\n\nTitle: {title}\n\n{content[:6000]}"
    return await _complete(prompt, settings)


async def suggest_tags(title: str, content: str, settings: Settings) -> list[str]:
    prompt = (
        "Suggest 3-5 short lowercase tags for this note. "
        "Return ONLY a JSON array of strings.\n\n"
        f"Title: {title}\n\n{content[:4000]}"
    )
    raw = await _complete(prompt, settings)
    if not raw:
        return []
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    try:
        tags = json.loads(match.group(0) if match else raw)
    except (ValueError, TypeError):
        return []
    if not isinstance(tags, list):
        return []
    cleaned: list[str] = []
    for tag in tags:
        if isinstance(tag, str):
            value = re.sub(r"[^a-z0-9-]+", "-", tag.strip().lower()).strip("-")
            if value and value not in cleaned:
                cleaned.append(value)
    return cleaned[:5]
