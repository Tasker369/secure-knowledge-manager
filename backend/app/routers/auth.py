from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import User
from ..security import (
    ACCESS_COOKIE,
    CSRF_COOKIE,
    create_access_token,
    get_current_user,
    hash_password,
    new_csrf_token,
    verify_password,
)
router = APIRouter(prefix="/auth", tags=["auth"])

# Very small in-process brute-force guard. For multi-instance deployments use Redis.
_failed_attempts: dict[str, deque[float]] = defaultdict(deque)
MAX_ATTEMPTS = 5
WINDOW_SECONDS = 60


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def ensure_admin(db: Session) -> None:
    settings = get_settings()
    existing = db.query(User).filter(User.username == settings.admin_username).first()
    if existing:
        return
    admin = User(
        username=settings.admin_username,
        password_hash=hash_password(settings.admin_password),
    )
    db.add(admin)
    db.commit()


@router.post("/login")
def login(
    request: Request,
    response: Response,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()
    ip = _client_ip(request)
    now = time.monotonic()

    attempts = _failed_attempts[ip]
    while attempts and now - attempts[0] > WINDOW_SECONDS:
        attempts.popleft()
    if len(attempts) >= MAX_ATTEMPTS:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many login attempts")

    user = db.query(User).filter(User.username == form.username).first()
    if not user or not verify_password(form.password, user.password_hash):
        attempts.append(now)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect username or password")

    attempts.clear()
    token = create_access_token(user.username, settings)
    csrf = new_csrf_token()

    response.set_cookie(
        ACCESS_COOKIE,
        token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=8 * 60 * 60,
        path="/",
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=8 * 60 * 60,
        path="/",
    )
    return {"username": user.username, "csrf_token": csrf}


@router.post("/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(CSRF_COOKIE, path="/")
    return {"ok": True}


@router.get("/me")
def me(username: str = Depends(get_current_user)) -> dict:
    return {"username": username}
