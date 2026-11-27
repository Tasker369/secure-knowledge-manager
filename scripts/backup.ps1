# Create a timestamped backup of all local user data.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$dataDir = Join-Path $root 'data'
$backupDir = Join-Path $root 'backups'

if (-not (Test-Path $dataDir)) {
    Write-Host 'No data directory to back up yet.'
    exit 0
}

New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$zip = Join-Path $backupDir "pkm-$stamp.zip"
Compress-Archive -Path (Join-Path $dataDir '*') -DestinationPath $zip -Force
Write-Host "Backup created: $zip"
