# Run the managed local development stack using the backend's existing venv.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$python = Join-Path $root 'backend\.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'Backend virtual environment missing. Complete Phase 02 first.'
}
& $python -u (Join-Path $PSScriptRoot 'supervise-local.py')
exit $LASTEXITCODE
