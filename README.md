# Personal Knowledge Management (PKM) App

[![CI](https://github.com/Tasker369/secure-knowledge-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/Tasker369/secure-knowledge-manager/actions/workflows/ci.yml)

A self-hosted, single-user knowledge base with optional AI assistance.

- **Backend:** Python + FastAPI, SQLAlchemy, SQLite/PostgreSQL, Alembic migrations, JWT auth
- **Frontend:** Node.js + Vite + React + TypeScript
- **Automation:** PowerShell bootstrap / run / backup / staged-file audit
- **AI:** Optional summaries, auto-tagging, and semantic search via an API key in `.env`; disabled by default

## Features

- Admin login with argon2 hashing, JWT access cookies, and rotating refresh tokens
- CSRF double-submit protection and per-IP login rate limiting (optional Redis backend)
- Notes with tags, SQLite FTS5 keyword search, optional vector/semantic search
- Local Markdown exports and attachment uploads under gitignored `data/`
- Tag filtering and AI search controls in the web UI
- Security audit log (auth events and note/attachment changes, never note content)
- Database schema managed by Alembic; upgrades run automatically on startup
- Backfill command to embed notes saved before AI was enabled

> ⚠️ This repository is public. User notes and secrets must stay local in `data/` and `.env`.

## Requirements

- Python 3.12+
- Node.js 22+
- Git
- Windows with PowerShell for the provided scripts (manual commands below work on Linux/macOS)

## Quick start (Windows)

```powershell
./scripts/bootstrap.ps1
./scripts/serve-dev.ps1
```

Then open `http://localhost:5173` and log in with the admin credentials written to `.env`.

### Linux / macOS

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
# Edit .env: generate SECRET_KEY / JWT_SECRET_KEY and set ADMIN_PASSWORD
cd frontend && npm ci && cd ..
```

In two terminals:

```bash
PYTHONPATH=backend python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
cd frontend && npm run dev
```

## Configuration

Copy `.env.example` to `.env` and set the secrets locally. Useful optional settings:

| Variable | Default | Purpose |
| --- | --- | --- |
| `ACCESS_TOKEN_MINUTES` | `15` | Short-lived access cookie; renewed with the refresh cookie |
| `REFRESH_TOKEN_DAYS` | `7` | Refresh cookie lifetime; tokens rotate on each use |
| `REDIS_URL` | empty | Shared login rate limiting across processes |
| `TRUSTED_PROXIES` | empty | IPs/CIDRs allowed to set `X-Forwarded-For`; use `127.0.0.1` behind the local proxy |
| `MAX_UPLOAD_MB` | `10` | Attachment size limit |
| `DATABASE_URL` | SQLite path | Use a `postgresql://…` URL for PostgreSQL |
| `AI_ENABLED` | `false` | Enables summaries, tag suggestions, and embeddings |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Model used for semantic search |

Schema changes are applied automatically on startup. To run them manually:

```bash
PYTHONPATH=backend alembic -c backend/alembic.ini upgrade head
```

To index notes created before you turned AI on:

```bash
PYTHONPATH=backend python -m app.cli reindex
```

Full-disk encryption (BitLocker/LUKS/FileVault) is the baseline at-rest protection;
see [DEPLOYMENT.md](DEPLOYMENT.md). There is no application-level data key by default.

## Tests

```bash
PYTHONPATH=backend python -m pytest backend/tests -q
cd frontend && npm ci && npm run build
```

## Security requirements (enforced)

- Never commit API keys, passwords, or tokens. Secrets live in `.env`, which is listed in `.gitignore`.
- `.env.example` is committed with placeholder values only.
- Private notes, documents, and learning materials stay in `data/` (gitignored) and are never uploaded to GitHub.
- Authentication: one admin account, argon2-hashed password, JWT in HttpOnly/Secure cookies, CSRF protection, login rate limiting, and a CORS allowlist.
- Code review: protected `main` requires a pull request, one approval, and green `backend`, `frontend`, and `secret-scan` checks before merge.
- Pre-commit hooks, CI secret scanning, and `scripts/audit-staged.ps1` must pass before code is merged.

Details: [SECURITY.md](SECURITY.md) · [DEPLOYMENT.md](DEPLOYMENT.md)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, branching, testing, and pull-request steps, and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for community expectations. The project is licensed under the [MIT License](LICENSE).

## Layout

```text
backend/    FastAPI application
frontend/   Vite + React UI
scripts/    PowerShell automation
data/       Local notes + database (gitignored)
.github/    CI, dependabot, PR template, CODEOWNERS
```
