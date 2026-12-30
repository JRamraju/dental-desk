# Start the original Nuxt server with the proven same-origin configuration.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Push-Location (Join-Path $root 'frontend')
try {
    $null = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health/ready' -TimeoutSec 10
    if (-not (Test-Path '.\module_layers\agenda\frontend' -PathType Container)) {
        throw 'Module symlink is missing. Run tools/desktop/repair-module-layers.ps1 first.'
    }
    if (-not (Test-Path '.\node_modules\.bin\nuxt.cmd' -PathType Leaf)) {
        throw 'Frontend dependencies missing. Run pnpm install --frozen-lockfile in frontend.'
    }
    if (Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction SilentlyContinue) {
        throw 'Port 3000 is already in use. Stop the previous frontend before starting this one.'
    }
    Remove-Item Env:DENTALPIN_VITEST_HOST_ONLY -ErrorAction SilentlyContinue
    $env:API_BASE_URL_SERVER = 'http://127.0.0.1:8000'
    $env:API_BASE_URL = 'http://127.0.0.1:3000'
    $env:NUXT_API_BASE_URL_SERVER = $env:API_BASE_URL_SERVER
    $env:NUXT_PUBLIC_API_BASE_URL = $env:API_BASE_URL
    $env:NUXT_API_PROXY = 'true'
    $env:DENTAL_DESK_DESKTOP = '1'
    $env:NUXT_DEVTOOLS = 'false'
    $env:NUXT_TELEMETRY_DISABLED = '1'
    & node scripts/modules-json.mjs ./module_layers
    if ($LASTEXITCODE -ne 0) { throw 'Module manifest generation failed.' }
    & pnpm run dev --host 127.0.0.1 --port 3000
    if ($LASTEXITCODE -ne 0) { throw 'Nuxt exited with an error.' }
} finally {
    Pop-Location
}
