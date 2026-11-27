# Run backend (uvicorn) and frontend (Vite) in separate processes.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    throw 'Run ./scripts/bootstrap.ps1 first.'
}

$backend = Start-Process -FilePath $venvPython `
    -ArgumentList '-m', 'uvicorn', 'app.main:app', '--reload', '--port', '8000' `
    -WorkingDirectory (Join-Path $root 'backend') -PassThru

$frontend = Start-Process -FilePath 'npm' `
    -ArgumentList 'run', 'dev' `
    -WorkingDirectory (Join-Path $root 'frontend') -PassThru

Write-Host "Backend PID: $($backend.Id)  http://localhost:8000"
Write-Host "Frontend PID: $($frontend.Id)  http://localhost:5173"
Write-Host 'Press Ctrl+C to stop both processes.'

try {
    Wait-Process -Id $backend.Id, $frontend.Id
} finally {
    Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue
    Stop-Process -Id $frontend.Id -Force -ErrorAction SilentlyContinue
}
