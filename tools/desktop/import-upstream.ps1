# Import the reviewed DentalPin baseline using the user's local Git credentials.
# Run from PowerShell. -Push explicitly opts in to pushing the merged commit.
param([switch]$Push)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$baseline = '97d8abcfde6d938de85bc1be9c21997c692ea03b'
$source = 'https://github.com/dentalpin/dentalpin.git'
function Invoke-Git {
    & git @args
    if ($LASTEXITCODE -ne 0) { throw "Git failed: $($args -join ' ')" }
}
Push-Location $root
try {
    $branch = (Invoke-Git branch --show-current).Trim()
    if ($branch -ne 'main') { throw 'Switch to main before importing.' }
    $origin = (Invoke-Git remote get-url origin).Trim()
    if ($origin -notmatch '^(https://github\.com/|git@github\.com:)JRamraju/dental-desk(\.git)?$') {
        throw "Unexpected origin: $origin"
    }
    if (Invoke-Git status --porcelain) { throw 'Commit or stash local changes before importing.' }
    Invoke-Git config --local core.longpaths true
    Invoke-Git pull --ff-only origin main
    Invoke-Git fetch --no-tags $source $baseline
    $fetched = (Invoke-Git rev-parse FETCH_HEAD).Trim()
    if ($fetched -ne $baseline) { throw 'Unexpected upstream revision.' }
    & git merge-base --is-ancestor $baseline HEAD
    $ancestorExit = $LASTEXITCODE
    if ($ancestorExit -eq 1) {
        # Only README.md is expected to overlap with the initial Dental Desk tree.
        # Abort on any other shared path rather than choosing a conflict resolution.
        $ours = @(Invoke-Git ls-tree -r --name-only HEAD)
        $theirs = @(Invoke-Git ls-tree -r --name-only $baseline)
        $known = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
        foreach ($p in $ours) { [void]$known.Add($p) }
        $overlap = @($theirs | Where-Object { $known.Contains($_) -and $_ -ne 'README.md' })
        if ($overlap.Count -gt 0) { throw "Unexpected overlapping paths: $($overlap -join ', ')" }
        # Retain the upstream README; the original Dental Desk README remains in history.
        Invoke-Git merge --allow-unrelated-histories --no-ff -X theirs $baseline -m 'chore: import pinned DentalPin source and history'
    } elseif ($ancestorExit -ne 0) {
        throw 'Could not verify ancestry.'
    }
    Invoke-Git merge-base --is-ancestor $baseline HEAD
    if (-not (Test-Path 'LICENSE') -or -not (Test-Path 'backend/pyproject.toml') -or -not (Test-Path 'frontend/package.json')) {
        throw 'Import verification failed; do not push.'
    }
    Invoke-Git diff --stat $baseline HEAD
    if ($Push) { Invoke-Git push origin main }
    else { Write-Host 'Import verified locally. Review the diff and run git push origin main when ready.' }
} finally {
    Pop-Location
}
