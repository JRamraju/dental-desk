# Phase 03: attach the development shell to the two separately running services.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path

function Assert-LoopbackListener {
    param([int]$Port, [string]$Service)
    $listeners = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
    if ($listeners.Count -eq 0) {
        throw "$Service is not listening on port $Port. Start it in its own terminal."
    }
    if (@($listeners | Where-Object { $_.LocalAddress -notin @('127.0.0.1','::1') }).Count -gt 0) {
        throw "$Service port $Port must be bound only to loopback."
    }
}

function Wait-LocalJson {
    param(
        [string]$Url,
        [string]$Label,
        [int]$Attempts = 3,
        [int]$TimeoutSeconds = 15
    )
    for ($attempt = 1; $attempt -le $Attempts; $attempt++) {
        $response = $null
        $request = $null
        $reason = 'Unexpected response'
        Write-Host "Checking $Label ($attempt/$Attempts): $Url"
        try {
            # These endpoints are local only. Do not send local requests
            # through a Windows system proxy or follow redirects.
            $request = [System.Net.HttpWebRequest]::Create($Url)
            $request.Method = 'GET'
            $request.Proxy = $null
            $request.AllowAutoRedirect = $false
            $request.Timeout = $TimeoutSeconds * 1000
            $request.ReadWriteTimeout = $TimeoutSeconds * 1000
            $request.Accept = 'application/json'
            $response = $request.GetResponse()
            if ([int]$response.StatusCode -eq 200 -and $response.ContentType -match '^application/json(?:\s*;|$)') {
                Write-Host "$Label ready (HTTP 200, JSON)."
                return
            }
            $reason = "HTTP $([int]$response.StatusCode), content type: $($response.ContentType)"
        } catch {
            $reason = $_.Exception.GetBaseException().Message
        } finally {
            if ($null -ne $response) { $response.Dispose() }
            if ($null -ne $request) { $request.Abort() }
        }
        Write-Warning "$Label not ready: $reason"
        if ($attempt -lt $Attempts) { Start-Sleep -Seconds 2 }
    }
    throw "$Label failed readiness checks. Inspect its terminal and test the URL directly: $Url"
}

Push-Location (Join-Path $root 'frontend')
try {
    if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
        throw 'Rust/Cargo is missing. Install the MSVC Rust toolchain.'
    }
    & cargo tauri --version
    if ($LASTEXITCODE -ne 0) {
        throw 'Install the pinned CLI: cargo install tauri-cli --version 2.13.1 --locked'
    }
    Assert-LoopbackListener -Port 8000 -Service 'FastAPI'
    Assert-LoopbackListener -Port 3000 -Service 'Nuxt'
    Wait-LocalJson -Url 'http://127.0.0.1:8000/health/ready' -Label 'Backend readiness' -Attempts 3 -TimeoutSeconds 10
    Wait-LocalJson -Url 'http://127.0.0.1:8000/api/v1/auth/setup/status' -Label 'Direct backend setup API' -Attempts 3 -TimeoutSeconds 15
    # A cold Nuxt development server can need longer on its first request.
    Wait-LocalJson -Url 'http://127.0.0.1:3000/api/v1/auth/setup/status' -Label 'Nuxt same-origin API proxy' -Attempts 6 -TimeoutSeconds 30
    Write-Host 'Backend and Nuxt API proxy responding. Launching native development window.'
    & cargo tauri dev
    if ($LASTEXITCODE -ne 0) { throw 'Tauri development launch failed.' }
} finally {
    Pop-Location
}
