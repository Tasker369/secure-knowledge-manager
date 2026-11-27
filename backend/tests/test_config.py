from app.config import Settings


def build(origins: str) -> Settings:
    return Settings(
        secret_key="s",
        jwt_secret_key="j",
        admin_username="admin",
        admin_password="p",
        allowed_origins=origins,
        database_url="sqlite:///./data/test.db",
        _env_file=None,
    )


def test_origins_parsing() -> None:
    settings = build("http://localhost:5173, https://example.com")
    assert settings.allowed_origins_list == [
        "http://localhost:5173",
        "https://example.com",
    ]


def test_cookie_secure_only_for_https() -> None:
    assert build("http://localhost:5173").cookie_secure is False
    assert build("https://pkm.example.com").cookie_secure is True
