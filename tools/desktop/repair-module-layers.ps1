# Restore the original Git-tracked module_layers symlink on Windows.
# Use an elevated PowerShell if Windows refuses to create symlinks.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Push-Location $root
try {
    $link = 'frontend/module_layers'
    $expected = '../backend/app/modules'
    $entry = & git ls-files -s -- $link
    if ($LASTEXITCODE -ne 0 -or $entry -notmatch '^120000 ') {
        throw 'Expected a tracked Git symbolic link; refusing to replace anything.'
    }
    $target = & git show ":$link"
    if ($LASTEXITCODE -ne 0 -or $target -ne $expected) {
        throw 'Unexpected link target; refusing to replace anything.'
    }
    $probe = Join-Path $link 'agenda/frontend/components/clinical/AppointmentCalendar.vue'
    if (-not (Test-Path 'backend/app/modules/agenda/frontend/components/clinical/AppointmentCalendar.vue' -PathType Leaf)) {
        throw 'Original backend module files missing.'
    }
    if (-not (Test-Path $probe -PathType Leaf)) {
        $existing = Get-Item -LiteralPath $link -Force -ErrorAction SilentlyContinue
        if ($null -ne $existing) {
            if ($existing.PSIsContainer -or $existing.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {
                throw 'Existing link/directory is not the expected working link; inspect manually.'
            }
            if ((Get-Content -LiteralPath $link -Raw).Trim() -ne $expected) {
                throw 'Existing file is not the expected Git placeholder; inspect manually.'
            }
        }
        & git -c core.symlinks=true checkout-index --force -- $link
        if ($LASTEXITCODE -ne 0) {
            throw 'Git could not create the link. Try an elevated PowerShell or enable Windows Developer Mode.'
        }
    }
    if (-not (Test-Path $probe -PathType Leaf)) {
        throw 'Module path still unresolved. Inspect Get-Item frontend/module_layers.'
    }
    $item = Get-Item -LiteralPath $link -Force
    if ($item.LinkType -ne 'SymbolicLink') {
        throw 'Expected the original symbolic link, not a copied directory or junction.'
    }
    & git config --local core.symlinks true
    if ($LASTEXITCODE -ne 0) { throw 'Could not save repository-local Git setting.' }
    Write-Host 'Original module_layers symbolic link verified.'
    & git status --short -- $link
} finally {
    Pop-Location
}
