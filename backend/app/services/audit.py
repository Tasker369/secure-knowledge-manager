from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import Request
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import AuditLog
from ..security import client_ip


def log_event(
    db: Session,
    event: str,
    settings: Settings,
    *,
    request: Request | None = None,
    username: str | None = None,
    target_id: int | None = None,
    detail: dict | None = None,
) -> AuditLog:
    """Record a security-relevant event.

    ``detail`` must never contain note titles, bodies, or file contents.
    The caller is responsible for committing the session.
    """
    entry = AuditLog(
        event=event,
        username=username,
        ip_address=client_ip(request, settings) if request is not None else None,
        target_id=target_id,
        detail_json=json.dumps(detail, sort_keys=True) if detail is not None else None,
        created_at=datetime.now(timezone.utc),
    )
    db.add(entry)
    return entry
