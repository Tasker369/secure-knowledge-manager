from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException, Request, status
from jose import JWTError, jwt
from passlib.context import CryptContext

from .config import Settings, get_settings

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

ACCESS_COOKIE = "pkm_access"
REFRESH_COOKIE = "pkm_refresh"
CSRF_COOKIE = "pkm_csrf"
CSRF_HEADER = "X-CSRF-Token"
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(
    subject: str,
    settings: Settings,
    expires_delta: timedelta | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_minutes))
    payload: dict[str, Any] = {"sub": subject, "iat": now, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str, settings: Settings) -> dict[str, Any] | None:
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[ALGORITHM])
    except JWTError:
        return None


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str, settings: Settings) -> str:
    digest = hashlib.sha256()
    digest.update(settings.secret_key.encode("utf-8"))
    digest.update(b":")
    digest.update(raw_token.encode("utf-8"))
    return digest.hexdigest()


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def csrf_tokens_match(cookie_value: str | None, header_value: str | None) -> bool:
    if not cookie_value or not header_value:
        return False
    return hmac.compare_digest(cookie_value, header_value)


def get_current_user(request: Request) -> str:
    settings = get_settings()
    token = request.cookies.get(ACCESS_COOKIE)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    payload = decode_access_token(token, settings)
    if not payload or not payload.get("sub"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    return str(payload["sub"])


def verify_csrf(request: Request) -> None:
    """Double-submit CSRF check for all state-changing requests."""
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    if not csrf_tokens_match(
        request.cookies.get(CSRF_COOKIE),
        request.headers.get(CSRF_HEADER),
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "CSRF validation failed")
