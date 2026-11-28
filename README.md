# Personal Knowledge Management (PKM) App

[![CI](https://github.com/Tasker369/secure-knowledge-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/Tasker369/secure-knowledge-manager/actions/workflows/ci.yml)

A self-hosted, single-user knowledge base with optional AI assistance.

- **Backend:** Python + FastAPI, SQLAlchemy, SQLite, JWT auth
- **Frontend:** Node.js + Vite + React + TypeScript
- **Automation:** PowerShell bootstrap / run / backup / staged-file audit
- **AI:** Optional summaries and auto-tagging via an API key stored in `.env`; disabled by default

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
