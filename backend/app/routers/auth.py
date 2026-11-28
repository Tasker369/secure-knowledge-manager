from __future__ import annotations

import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import RefreshToken, User
from ..services import audit
from ..security import (
    ACCESS_COOKIE,
    CSRF_COOKIE,
    REFRESH_COOKIE,
    client_ip,
    create_access_token,
    get_current_user,
    hash_password,
    hash_refresh_token,
    new_csrf_token,
    new_refresh_token,
    verify_csrf,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])

_failed_attempts: dict[str, deque[float]] = defaultdict(deque)
MAX_ATTEMPTS = 5
WINDOW_SECONDS = 60


def _redis_client(settings):
    if not settings.redis_url:
        return None
    try:
        import redis
    except ImportError:
        return None
    try:
        return redis.from_url(settings.redis_url)
    except Exception:
        return None


def _rate_limited(ip: str, settings) -> bool:
    client = _redis_client(settings)
    if client is not None:
        key = f"pkm:login:{ip}"
        try:
            count = client.incr(key)
            if count == 1:
                client.expire(key, WINDOW_SECONDS)
            return count > MAX_ATTEMPTS
        except Exception:
            pass  # fall back to in-process guard

    attempts = _failed_attempts[ip]
    now = time.monotonic()
    while attempts and now - attempts[0] > WINDOW_SECONDS:
        attempts.popleft()
    if len(attempts) >= MAX_ATTEMPTS:
        return True
    attempts.append(now)
    return False


def _clear_rate_limit(ip: str, settings) -> None:
    client = _redis_client(settings)
    if client is not None:
        try:
            client.delete(f"pkm:login:{ip}")
        except Exception:
            pass
    _failed_attempts.pop(ip, None)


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


def _issue_tokens(
    response: Response, db: Session, user: User, settings
) -> str:
    access_token = create_access_token(user.username, settings)
    refresh_raw = new_refresh_token()
    record = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(refresh_raw, settings),
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=settings.refresh_token_days),
    )
    db.add(record)
    db.commit()

    csrf = new_csrf_token()
    response.set_cookie(
        ACCESS_COOKIE,
        access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.access_token_minutes * 60,
        path="/",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        refresh_raw,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.refresh_token_days * 86400,
        path="/",
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.refresh_token_days * 86400,
        path="/",
    )
    return csrf


@router.post("/login")
def login(
    request: Request,
    response: Response,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()
    ip = client_ip(request, settings)

    if _rate_limited(ip, settings):
        audit.log_event(
            db,
            "auth.rate_limited",
            settings,
            request=request,
            username=form.username,
        )
        db.commit()
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many login attempts")

    user = db.query(User).filter(User.username == form.username).first()
    if not user or not verify_password(form.password, user.password_hash):
        audit.log_event(
            db,
            "auth.login_failed",
            settings,
            request=request,
            username=form.username,
        )
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect username or password")

    _clear_rate_limit(ip, settings)
    audit.log_event(
        db, "auth.login_success", settings, request=request, username=user.username
    )
    csrf = _issue_tokens(response, db, user, settings)
    return {"username": user.username, "csrf_token": csrf}


@router.post("/refresh", dependencies=[Depends(verify_csrf)])
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()

    def reject(reason: str) -> None:
        audit.log_event(
            db,
            "auth.refresh_failed",
            settings,
            request=request,
            detail={"reason": reason},
        )
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired refresh token")

    raw = request.cookies.get(REFRESH_COOKIE)
    if not raw:
        reject("missing")

    record = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.token_hash == hash_refresh_token(raw, settings),
            RefreshToken.revoked.is_(False),
        )
        .first()
    )
    if not record:
        reject("invalid")
    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        reject("expired")

    user = db.get(User, record.user_id)
    if not user:
        reject("unknown_user")

    audit.log_event(
        db, "auth.refresh_success", settings, request=request, username=user.username
    )
    record.revoked = True
    db.commit()
    csrf = _issue_tokens(response, db, user, settings)
    return {"username": user.username, "csrf_token": csrf}


@router.post("/logout", dependencies=[Depends(verify_csrf)])
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()
    raw = request.cookies.get(REFRESH_COOKIE)
    if raw:
        record = (
            db.query(RefreshToken)
            .filter(RefreshToken.token_hash == hash_refresh_token(raw, settings))
            .first()
        )
        if record:
            record.revoked = True
            db.commit()

    audit.log_event(
        db,
        "auth.logout",
        settings,
        request=request,
        username=settings.admin_username,
    )
    db.commit()

    for cookie in (ACCESS_COOKIE, REFRESH_COOKIE, CSRF_COOKIE):
        response.delete_cookie(cookie, path="/")
    return {"ok": True}


@router.get("/me")
def me(username: str = Depends(get_current_user)) -> dict:
    return {"username": username}
