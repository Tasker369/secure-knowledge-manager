#!/usr/bin/env bash
# Build the frontend and run the API in production mode (no reload, one worker).
# Run behind an HTTPS reverse proxy; see deploy/Caddyfile or deploy/nginx.conf.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
python -m pip install -r backend/requirements.txt

(
  cd frontend
  npm ci
  npm run build
)

export PYTHONPATH=backend
echo "Starting API on 127.0.0.1:8000 (single worker for in-memory rate limiting)…"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
