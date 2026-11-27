# Bootstrap the local development environment.
# Safe to re-run; never overwrites an existing .env.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function New-HexSecret {
    $value = & py -c "import secrets; print(secrets.token_hex(32))" 2>$null
    if ($LASTEXITCODE -eq 0 -and $value) { return ($value | Out-String).Trim() }
    return [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
}

$envPath = Join-Path $root '.env'
if (-not (Test-Path $envPath)) {
    Copy-Item (Join-Path $root '.env.example') $envPath
    $lines = Get-Content $envPath
    $secret = New-HexSecret
    $jwtSecret = New-HexSecret
    $lines = $lines | ForEach-Object {
        $_ -replace '^SECRET_KEY=.*', "SECRET_KEY=$secret" `
           -replace '^JWT_SECRET_KEY=.*', "JWT_SECRET_KEY=$jwtSecret" `
           -replace '^ADMIN_PASSWORD=.*', ('ADMIN_PASSWORD=' + [guid]::NewGuid().ToString('N'))
    }
    Set-Content -Path $envPath -Value $lines -Encoding UTF8
    Write-Host "Created .env with fresh local secrets. Change ADMIN_PASSWORD if you like."
} else {
    Write-Host ".env already exists; leaving it untouched."
}

$venvPython = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    Write-Host 'Creating Python virtual environment…'
    & py -m venv (Join-Path $root '.venv')
}

Write-Host 'Installing Python dependencies…'
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r (Join-Path $root 'backend\requirements.txt')
& $venvPython -m pip install pre-commit pytest

if (Test-Path (Join-Path $root '.git')) {
    Write-Host 'Installing pre-commit hooks…'
    & $venvPython -m pre_commit install
} else {
    Write-Host 'No .git directory yet; run "git init" then "pre-commit install".'
}

Write-Host 'Installing frontend dependencies…'
Push-Location (Join-Path $root 'frontend')
try {
    & npm install
} finally {
    Pop-Location
}

Write-Host "`nBootstrap complete. Run ./scripts/serve-dev.ps1 to start the app."
