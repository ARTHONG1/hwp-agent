# Windows bootstrap. Only the job receipt goes to stdout.
[CmdletBinding()]
param(
    [string] $Workspace = (Join-Path $env:USERPROFILE 'HWP-Workspace'),
    [string[]] $Files = @()
)
$ErrorActionPreference = 'Stop'
$target = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Workspace))
$python = Join-Path $target '.hwp-tools\python\python.exe'
$marker = Join-Path $target '.hwp-tools\setup.json'
$paths = @(
    foreach ($file in $Files) {
        $item = Get-Item -LiteralPath $file -ErrorAction Stop
        if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Expected a regular attachment'
        }
        $item.FullName
    }
)
if (-not (Test-Path -LiteralPath $marker -PathType Leaf)) {
    & (Join-Path $PSScriptRoot 'setup-hwp-workspace\setup.cmd') $target | ForEach-Object { [Console]::Error.WriteLine($_) }
    if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne 3) { throw 'Workspace setup failed' }
}
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Workspace runtime missing' }
$before = [Console]::OutputEncoding
try {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    & $python -B -s -X utf8 (Join-Path $PSScriptRoot 'start.py') --windows --workspace $target -- @paths
    if ($LASTEXITCODE -ne 0) { throw 'Document intake failed' }
} finally {
    [Console]::OutputEncoding = $before
}
