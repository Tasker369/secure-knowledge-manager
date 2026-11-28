# Fail if staged files include secrets or private user content.
# Run before every commit: ./scripts/audit-staged.ps1
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path (Join-Path $root '.git'))) {
    Write-Host 'Not a git repository; nothing to audit.'
    exit 0
}

$staged = @(git diff --cached --name-only)
if ($staged.Count -eq 0) {
    Write-Host 'No staged files.'
    exit 0
}

$allowed = '^(\.env\.example|\.gitattributes|\.gitignore|\.pre-commit-config\.yaml|README\.md|SECURITY\.md|DEPLOYMENT\.md|CONTRIBUTING\.md|CODE_OF_CONDUCT\.md|LICENSE|backend/|frontend/|scripts/|deploy/|\.github/)'
$denied = '(\.env($|\.)|/data/|^data/|/uploads/|^uploads/|/private/|^private/|/notes/|^notes/|\.(db|sqlite|sqlite3|pdf|docx|doc|epub|mobi|pem|key|pfx|p12)$)'

$bad = @()
foreach ($file in $staged) {
    if ($file -eq '.env.example') { continue }
    if ($file -match $denied) { $bad += "$file (private/secret pattern)" }
    elseif ($file -notmatch $allowed) { $bad += "$file (not in allowlist)" }
}

if ($bad.Count -gt 0) {
    Write-Error "Staged-file audit FAILED:`n$($bad -join "`n")"
    exit 1
}

Write-Host "Staged-file audit passed ($($staged.Count) file(s))."
