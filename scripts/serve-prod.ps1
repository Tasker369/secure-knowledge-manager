# Build the frontend and run the API in production mode (no reload, one worker).
# Run behind an HTTPS reverse proxy; see deploy/Caddyfile or deploy/nginx.conf.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$venvPython = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    throw 'Run ./scripts/bootstrap.ps1 first.'
}

Write-Host 'Building frontend…'
Push-Location (Join-Path $root 'frontend')
try {
    & npm ci
    if ($LASTEXITCODE -ne 0) { throw 'npm ci failed' }
    & npm run build
    if ($LASTEXITCODE -ne 0) { throw 'npm run build failed' }
} finally {
    Pop-Location
}

$env:PYTHONPATH = 'backend'
Write-Host 'Starting API on 127.0.0.1:8000 (single worker for in-memory rate limiting)…'
& $venvPython -m uvicorn app.main:app --host 127.0.0.1 --port 8000
