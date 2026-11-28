from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment / .env.

    Secrets have no safe defaults: startup fails if they are missing.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    secret_key: str
    jwt_secret_key: str
    admin_username: str = "admin"
    admin_password: str
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    database_url: str = "sqlite:///./data/pkm.db"
    # Comma-separated IPs/CIDRs allowed to set X-Forwarded-For. Empty = ignore it.
    trusted_proxies: str = ""
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    max_upload_mb: int = 10
    redis_url: str | None = None
    ai_enabled: bool = False
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    @property
    def allowed_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def trusted_proxy_list(self) -> list[str]:
        return [item.strip() for item in self.trusted_proxies.split(",") if item.strip()]

    @property
    def cookie_secure(self) -> bool:
        """Use Secure cookies only when every allowed origin is HTTPS."""
        origins = self.allowed_origins_list
        return bool(origins) and all(o.startswith("https://") for o in origins)


@lru_cache
def get_settings() -> Settings:
    return Settings()
