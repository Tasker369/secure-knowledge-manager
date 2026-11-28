# Deployment & repository hardening

## Running the app remotely

The FastAPI process serves both the API and the built frontend (`frontend/dist`).
Build the frontend, then run uvicorn from the repository root:

```powershell
cd frontend
npm ci
npm run build
cd ..
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Terminate HTTPS at a reverse proxy. Example Caddyfile:

```caddyfile
pkm.example.com {
    encode gzip
    reverse_proxy 127.0.0.1:8000
    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
    }
}
```

Set `ALLOWED_ORIGINS=https://pkm.example.com` in `.env`. The backend then
issues `Secure` cookies automatically. Do not expose port 8000 directly.

## GitHub settings to enable on the public repository

1. **Settings → Code security**: enable Secret scanning, push protection, and Dependabot alerts.
2. **Settings → Branches**: protect `main`:
   - require a pull request before merging
   - require at least 1 approving review
   - require status checks (`backend`, `frontend`, `secret-scan`) to pass
   - require CODEOWNERS review
   - dismiss stale approvals, block force pushes and deletions
3. CODEOWNERS is set to `@Tasker369`; update it if repository ownership changes.
4. Never disable the staged-file audit: `./scripts/audit-staged.ps1`.

## Backups and rotation

- Schedule `./scripts/backup.ps1` with Windows Task Scheduler. Backups go to `backups/` (gitignored).
- Rotate `SECRET_KEY`, `JWT_SECRET_KEY`, and `ADMIN_PASSWORD` if you suspect exposure.
- If AI is enabled, rotate `OPENAI_API_KEY` periodically and keep `AI_ENABLED=false` when unused.
