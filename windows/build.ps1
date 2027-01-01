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
$prefix = Join-Path $out ('badge-' + [guid]::NewGuid().ToString('N'))
$drawer = $prefix + '.exe'
$icon = $prefix + '.ico'
$manifest = Join-Path $PSScriptRoot 'launcher.manifest'
$badge = Join-Path $PSScriptRoot 'Badge.cs'
$flags = @('/nologo', '/target:winexe', '/platform:x64', '/optimize+', '/utf8output', "/out:$target",
    "/win32icon:$icon", "/win32manifest:$manifest",
    '/r:System.IO.Compression.dll', '/r:System.IO.Compression.FileSystem.dll',
    '/r:System.Windows.Forms.dll', '/r:System.Drawing.dll',
    (Join-Path $PSScriptRoot 'Runtime.cs'), (Join-Path $PSScriptRoot 'Start.cs'),
    (Join-Path $PSScriptRoot 'ConsoleArt.cs'), (Join-Path $PSScriptRoot 'Deck.cs'),
    (Join-Path $PSScriptRoot 'PanelKey.cs'))
try {
    & $compiler /nologo /target:exe /platform:x64 /optimize+ "/out:$drawer" /r:System.Drawing.dll $badge
    if ($LASTEXITCODE -ne 0) { throw 'Icon builder compilation failed.' }
    & $drawer $icon
    if ($LASTEXITCODE -ne 0) { throw 'Icon generation failed.' }
    & $compiler @flags
    if ($LASTEXITCODE -ne 0) { throw 'Compilation failed.' }
} finally {
    foreach ($tempFile in @($icon, $drawer)) {
        if (Test-Path -LiteralPath $tempFile -PathType Leaf) {
            Remove-Item -LiteralPath $tempFile
        }
    }
}
Get-FileHash -LiteralPath $target -Algorithm SHA256
