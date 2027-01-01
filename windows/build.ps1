param([Parameter(Mandatory=$true)][string]$OutputDirectory)
$ErrorActionPreference = 'Stop'
$root = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if ($out -eq $root -or $out.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Choose an output directory outside the source tree.'
}
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path -LiteralPath $compiler -PathType Leaf)) { throw 'Install .NET Framework 4.8.' }
[System.IO.Directory]::CreateDirectory($out) | Out-Null
$target = Join-Path $out 'OpenGalacticaArcade.exe'
if (Test-Path -LiteralPath $target) { throw 'Choose a clean output directory.' }
$flags = @('/nologo', '/target:winexe', '/platform:x64', '/optimize+', '/utf8output', "/out:$target",
    '/r:System.IO.Compression.dll', '/r:System.IO.Compression.FileSystem.dll',
    '/r:System.Windows.Forms.dll', '/r:System.Drawing.dll',
    (Join-Path $PSScriptRoot 'Runtime.cs'), (Join-Path $PSScriptRoot 'Start.cs'))
& $compiler @flags
if ($LASTEXITCODE -ne 0) { throw 'Compilation failed.' }
Get-FileHash -LiteralPath $target -Algorithm SHA256
