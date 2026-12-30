# Explicit, separate local PostgreSQL profile. Never modifies backend/.env.
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('init', 'run', 'upgrade', 'backup', 'verify', 'restore-check', 'auto-backup-on', 'auto-backup-off')]
    [string]$Action
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$python = Join-Path $root 'backend\.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'Backend virtual environment missing. Complete Phase 02 first.'
}
& $python -u (Join-Path $PSScriptRoot 'supervise-local.py') --private $Action
exit $LASTEXITCODE
