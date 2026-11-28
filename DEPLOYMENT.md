# Deployment & repository hardening

## Running the app remotely

The FastAPI process serves both the API and the built frontend (`frontend/dist`).

- Windows: `./scripts/serve-prod.ps1`
- Linux/macOS: `bash scripts/serve-prod.sh`

Both scripts build the frontend and run uvicorn on `127.0.0.1:8000` with a
**single worker**. If you must run multiple workers, set `REDIS_URL` so login
rate limiting is shared; otherwise keep one worker.

On startup the app applies Alembic migrations automatically. For PostgreSQL,
set `DATABASE_URL=postgresql://…` in `.env` and run migrations once before
starting workers:

```bash
PYTHONPATH=backend alembic -c backend/alembic.ini upgrade head
```

Terminate HTTPS at a reverse proxy. Ready-to-edit templates:

- `deploy/Caddyfile` — uses `{$PKM_DOMAIN}`; set it in the environment or an envfile.
- `deploy/nginx.conf` — replace the domain and certificate paths.

Set `ALLOWED_ORIGINS=https://pkm.example.com` in `.env`. The backend then
issues `Secure` cookies automatically. Do not expose port 8000 directly.

## GitHub settings to enable on the public repository

1. **Settings → Code security**: enable Secret scanning, push protection, and Dependabot alerts.
2. **Settings → Branches**: protect `main`:
   - require a pull request before merging
   - require at least 1 approving review
   - require status checks (`backend`, `frontend`, `secret-scan`) to pass
   - dismiss stale approvals, block force pushes and deletions
   - do **not** require CODEOWNERS review until a second reviewer exists
3. CODEOWNERS is set to `@Tasker369`; update it if repository ownership changes.
4. Require code-owner review only after adding a second reviewer — GitHub does not count an author's self-approval, so a sole maintainer would be blocked.
5. Never disable the staged-file audit: `./scripts/audit-staged.ps1`.

## Backups and rotation

- Schedule `./scripts/backup.ps1` with Windows Task Scheduler. Backups go to `backups/` (gitignored).
- Rotate `SECRET_KEY`, `JWT_SECRET_KEY`, and `ADMIN_PASSWORD` if you suspect exposure. Rotating `SECRET_KEY` invalidates stored refresh tokens; users log in again.
- If AI is enabled, rotate `OPENAI_API_KEY` periodically and keep `AI_ENABLED=false` when unused.
- Refresh tokens are hashed at rest in `refresh_tokens` and revoked on rotation or logout.
- Tune `ACCESS_TOKEN_MINUTES`, `REFRESH_TOKEN_DAYS`, and `MAX_UPLOAD_MB` in `.env` to match your exposure risk.
