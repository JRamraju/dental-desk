# Restricted DACL for the dedicated per-user development profile only.
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Profile,
    [switch]$ResetChildren
)
$ErrorActionPreference = 'Stop'
$allowed = @(
    (Join-Path $env:LOCALAPPDATA 'DentalDesk\private-development'),
    (Join-Path $env:LOCALAPPDATA 'DentalDesk\installed-profile')
) | ForEach-Object { [IO.Path]::GetFullPath($_).TrimEnd('\') }
if ([IO.Path]::GetFullPath($Profile).TrimEnd('\') -notin $allowed) {
    throw 'Refusing ACL changes outside the private development profile.'
}
$item = Get-Item -LiteralPath $Profile -Force
if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Private profile must be an ordinary directory.'
}
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User
$system = [Security.Principal.SecurityIdentifier]::new('S-1-5-18')
$acl = [Security.AccessControl.DirectorySecurity]::new()
$acl.SetAccessRuleProtection($true, $false)
$acl.SetOwner($sid)
foreach ($identity in @($sid, $system)) {
    $rule = [Security.AccessControl.FileSystemAccessRule]::new(
        $identity, [Security.AccessControl.FileSystemRights]::FullControl,
        [Security.AccessControl.InheritanceFlags]'ContainerInherit, ObjectInherit',
        [Security.AccessControl.PropagationFlags]::None,
        [Security.AccessControl.AccessControlType]::Allow)
    $acl.AddAccessRule($rule)
}
Set-Acl -LiteralPath $Profile -AclObject $acl
if ($ResetChildren -and @(Get-ChildItem -LiteralPath $Profile -Force).Count -gt 0) {
    # Existing Phase 5 profile: Python already rejected reparse points.
    # Reset descendants to inherit only the protected parent DACL.
    & icacls.exe (Join-Path $Profile '*') /reset /T /L /Q
    if ($LASTEXITCODE -ne 0) { throw 'Could not restrict existing private profile permissions.' }
}
