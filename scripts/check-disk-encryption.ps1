# Read-only check of full-disk encryption (Windows BitLocker).
# This script never enables encryption or changes keys.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Continue'

Write-Host 'Full-disk encryption check (Windows BitLocker)'

try {
    $volumes = @(Get-BitLockerVolume -ErrorAction Stop)
} catch {
    Write-Warning 'Get-BitLockerVolume is unavailable. Run this in an elevated PowerShell on Windows, or verify BitLocker manually.'
    exit 2
}

$fixed = @($volumes | Where-Object { $_.VolumeType -in @('OperatingSystem', 'Fixed') })
if ($fixed.Count -eq 0) {
    Write-Warning 'No fixed volumes were reported by BitLocker.'
    exit 2
}

$unprotected = @()
foreach ($volume in $fixed) {
    $label = $volume.MountPoint
    if (-not [string]::IsNullOrWhiteSpace($volume.VolumeName)) {
        $label = "$label ($($volume.VolumeName))"
    }
    Write-Host ('{0}: {1}' -f $label, $volume.ProtectionStatus)
    if ($volume.ProtectionStatus -ne 'On') {
        $unprotected += $label
    }
}

if ($unprotected.Count -gt 0) {
    Write-Warning ('BitLocker is not protecting: {0}' -f ($unprotected -join ', '))
    Write-Warning 'Enable BitLocker before treating this deployment as hardened.'
    exit 1
}

Write-Host 'BitLocker is On for all fixed volumes.'
exit 0
