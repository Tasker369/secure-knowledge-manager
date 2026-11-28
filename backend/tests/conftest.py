"""Test environment setup.

Set an isolated database *before* any application module is imported, because
``app.db`` builds its engine at import time.
"""
from __future__ import annotations

import os
from pathlib import Path

TEST_DB = Path("data/test-app.db")
TEST_DB.parent.mkdir(parents=True, exist_ok=True)
TEST_DB.unlink(missing_ok=True)

os.environ.update(
    {
        "SECRET_KEY": "test-secret-key",  # pragma: allowlist secret
        "JWT_SECRET_KEY": "test-jwt-secret-key",  # pragma: allowlist secret
        "ADMIN_USERNAME": "admin",
        "ADMIN_PASSWORD": "test-admin-password",  # pragma: allowlist secret
        "ALLOWED_ORIGINS": "http://localhost:5173",
        "DATABASE_URL": f"sqlite:///{TEST_DB.as_posix()}",
        "AI_ENABLED": "false",
        "REDIS_URL": "",
    }
)
