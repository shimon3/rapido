# Local, non-reparse path checks for read-only VM evidence. Not an independent
# trust boundary against a process already running as the same Windows user.
function Get-RapidoLocalItem {
  [CmdletBinding()]
  param([Parameter(Mandatory=$true)][string]$Path,
        [Parameter(Mandatory=$true)][ValidateSet('File','Directory')][string]$Kind)
  # Reject UNC, devices, provider paths, drive-relative paths and ADS before IO.
  if ($Path -notmatch '^[A-Za-z]:\\' -or $Path.Substring(2).Contains(':')) {
    throw 'An absolute local Windows drive path is required.'
  }
  $full = [IO.Path]::GetFullPath($Path)
  $root = [IO.Path]::GetPathRoot($full)
  $drive = [IO.DriveInfo]::new($root)
  if ($drive.DriveType -ne [IO.DriveType]::Fixed) { throw 'Only fixed local drives are allowed.' }
  $current = $root
  $item = Get-Item -LiteralPath $current -Force -ErrorAction Stop
  foreach ($part in ($full.Substring($root.Length) -split '\\' | Where-Object { $_ })) {
    $current = Join-Path $current $part
    $item = Get-Item -LiteralPath $current -Force -ErrorAction Stop
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse points are not allowed.' }
  }
  if (($Kind -eq 'Directory') -ne [bool]$item.PSIsContainer) { throw 'Unexpected filesystem item kind.' }
  return $item
}
Export-ModuleMember -Function Get-RapidoLocalItem
