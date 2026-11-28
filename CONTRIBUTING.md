# Contributing

Thanks for helping improve the Personal Knowledge Management app.

## Ground rules

- Never commit API keys, passwords, tokens, or `.env` files.
- Never commit private notes, documents, learning materials, or anything from `data/`, `uploads/`, `private/`, or `notes/`.
- Keep secrets in `.env` (gitignored) and use `.env.example` for placeholders only.
- All changes to `main` go through a pull request with green CI and an approving review.

## Setup

### Windows

```powershell
./scripts/bootstrap.ps1
./scripts/serve-dev.ps1
```

### Linux / macOS

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
# Edit .env: generate SECRET_KEY / JWT_SECRET_KEY and set ADMIN_PASSWORD
cd frontend && npm ci && cd ..
```

Run the two processes in separate terminals:

```bash
PYTHONPATH=backend python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
cd frontend && npm run dev
```

Open `http://localhost:5173` and log in with the credentials in `.env`.

## Branching

Create a branch from `main` using a descriptive prefix:

- `feature/<short-description>`
- `fix/<short-description>`
- `docs/<short-description>`
- `chore/<short-description>`

## Before opening a pull request

Run the checks locally:

```powershell
# Windows
.\scripts\audit-staged.ps1
$env:PYTHONPATH="backend"; python -m pytest backend/tests -q
cd frontend; npm ci; npm run build
```

```bash
# Linux / macOS
python -m pytest backend/tests -q   # with PYTHONPATH=backend
cd frontend && npm ci && npm run build
```

Install the secret-scanning hooks once after cloning:

```powershell
python -m pip install pre-commit
python -m pre_commit install
```

## Pull request checklist

- [ ] No secrets, `.env` files, databases, or private documents are included
- [ ] `.env.example` contains placeholders only
- [ ] Tests pass and the frontend builds
- [ ] `scripts/audit-staged.ps1` passes
- [ ] New dependencies are reviewed and pinned where practical
- [ ] Auth / access-control changes are explained in the PR description

Request review from **@Tasker369**. The protected `main` branch requires one approval and the `backend`, `frontend`, and `secret-scan` CI checks to pass.

## Code of conduct

By participating you agree to abide by [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). Report unacceptable behavior privately to the repository owner.
