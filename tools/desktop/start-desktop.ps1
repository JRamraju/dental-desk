# Phase 03: attach the development shell to the two separately running services.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Push-Location (Join-Path $root 'frontend')
try {
    if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
        throw 'Rust/Cargo is missing. Install the MSVC Rust toolchain.'
    }
    & cargo tauri --version
    if ($LASTEXITCODE -ne 0) {
        throw 'Install the pinned CLI: cargo install tauri-cli --version 2.13.1 --locked'
    }
    $null = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health/ready' -TimeoutSec 10
    $status = Invoke-WebRequest -Uri 'http://127.0.0.1:3000/api/v1/auth/setup/status' -UseBasicParsing -TimeoutSec 15
    if ($status.StatusCode -ne 200 -or $status.Headers['Content-Type'] -notmatch 'application/json') {
        throw 'Nuxt same-origin API proxy is not ready. Start pnpm run desktop:frontend.'
    }
    # Reject a frontend listener bound to a public interface.
    $listeners = @(Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction Stop)
    if ($listeners.Count -eq 0 -or @($listeners | Where-Object { $_.LocalAddress -notin @('127.0.0.1','::1') }).Count -gt 0) {
        throw 'Frontend port 3000 must be bound only to loopback.'
    }
    Write-Host 'Backend and Nuxt API proxy responding. Launching native development window.'
    & cargo tauri dev
    if ($LASTEXITCODE -ne 0) { throw 'Tauri development launch failed.' }
} finally {
    Pop-Location
}
