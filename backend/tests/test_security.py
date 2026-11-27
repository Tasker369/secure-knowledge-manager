from datetime import timedelta

from jose import jwt

from app.config import Settings
from app.security import (
    csrf_tokens_match,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def make_settings() -> Settings:
    return Settings(
        secret_key="test-secret-key",  # pragma: allowlist secret
        jwt_secret_key="test-jwt-secret-key",  # pragma: allowlist secret
        admin_username="admin",
        admin_password="test-password",  # pragma: allowlist secret
        database_url="sqlite:///./data/test.db",
        _env_file=None,
    )


def test_password_hashing() -> None:
    hashed = hash_password("correct horse battery staple")
    assert hashed != "correct horse battery staple"
    assert verify_password("correct horse battery staple", hashed)
    assert not verify_password("wrong", hashed)


def test_jwt_roundtrip() -> None:
    settings = make_settings()
    token = create_access_token("alice", settings, timedelta(minutes=5))
    payload = decode_access_token(token, settings)
    assert payload is not None
    assert payload["sub"] == "alice"
    assert decode_access_token(token + "tampered", settings) is None


def test_jwt_rejects_wrong_key() -> None:
    settings = make_settings()
    token = create_access_token("alice", settings)
    other = make_settings()
    object.__setattr__(other, "jwt_secret_key", "different-key")
    assert decode_access_token(token, other) is None


def test_csrf_double_submit() -> None:
    assert csrf_tokens_match("abc123", "abc123")
    assert not csrf_tokens_match("abc123", "abc124")
    assert not csrf_tokens_match(None, "abc123")
