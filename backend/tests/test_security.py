from datetime import timedelta

import pytest
from jose import jwt
from starlette.requests import Request

from app.config import Settings
from app.security import (
    client_ip,
    csrf_tokens_match,
    create_access_token,
    decode_access_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
)
from app.services.embeddings import cosine_similarity, decode_vector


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


def test_access_token_uses_configured_lifetime() -> None:
    settings = make_settings()
    payload = decode_access_token(create_access_token("alice", settings), settings)
    assert payload is not None
    assert payload["exp"] - payload["iat"] == settings.access_token_minutes * 60


def test_refresh_tokens_are_hashed() -> None:
    settings = make_settings()
    token = new_refresh_token()
    digest = hash_refresh_token(token, settings)
    assert digest == hash_refresh_token(token, settings)
    assert digest != hash_refresh_token(new_refresh_token(), settings)
    assert token not in digest


def make_request(client_host: str, forwarded: str | None = None) -> Request:
    headers: list[tuple[bytes, bytes]] = []
    if forwarded is not None:
        headers.append((b"x-forwarded-for", forwarded.encode()))
    return Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/",
            "raw_path": b"/",
            "query_string": b"",
            "headers": headers,
            "client": (client_host, 12345),
            "server": ("testserver", 80),
        }
    )


def test_client_ip_ignores_spoofed_forwarded_header() -> None:
    settings = make_settings()  # no trusted proxies configured
    request = make_request("203.0.113.9", "1.2.3.4")
    assert client_ip(request, settings) == "203.0.113.9"


def test_client_ip_uses_trusted_proxy_chain() -> None:
    settings = make_settings()
    monkeypatch_settings(settings, "127.0.0.1,10.0.0.0/8")
    request = make_request("127.0.0.1", "10.0.0.5, 198.51.100.7, 127.0.0.1")
    assert client_ip(request, settings) == "198.51.100.7"


def monkeypatch_settings(settings: Settings, proxies: str) -> None:
    object.__setattr__(settings, "trusted_proxies", proxies)


def test_vector_helpers() -> None:
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)
    assert cosine_similarity([], [1.0]) == 0.0
    assert decode_vector("[0.1, 0.2]") == [0.1, 0.2]
    assert decode_vector("not json") == []
