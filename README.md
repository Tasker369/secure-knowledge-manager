# Personal Knowledge Management (PKM) App

A self-hosted, single-user knowledge base with optional AI assistance.

- **Backend:** Python + FastAPI, SQLAlchemy, SQLite, JWT auth
- **Frontend:** Node.js + Vite + React + TypeScript
- **Automation:** PowerShell bootstrap / run / backup / staged-file audit
- **AI:** Optional summaries and auto-tagging via an API key stored in `.env`

> ⚠️ This repository is public. User notes and secrets must stay local in `data/` and `.env`.

## Quick start (Windows)

```powershell
./scripts/bootstrap.ps1
./scripts/serve-dev.ps1
```

Then open `http://localhost:5173` and log in with the admin credentials from `.env`.

## Security

See [SECURITY.md](SECURITY.md) and [DEPLOYMENT.md](DEPLOYMENT.md). In short:

- `.env` is gitignored; `.env.example` contains placeholders only.
- All user content lives in `data/` and is gitignored.
- Pre-commit hooks and CI scan for secrets.
- Pull requests require review before merge.

## Layout

```text
backend/    FastAPI application
frontend/   Vite + React UI
scripts/    PowerShell automation
data/       Local notes + database (gitignored)
.github/    CI, dependabot, PR template, CODEOWNERS
```
