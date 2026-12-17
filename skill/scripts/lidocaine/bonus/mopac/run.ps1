param(
    [string]$OutputDirectory = (Join-Path $PSScriptRoot '../../../../references/lidocaine/bonus/mopac/results')
)
$ErrorActionPreference = 'Stop'
$version = '23.2.6'
$expected = '7A6FF27CFD3B7653CA6C60798BBA6A0BBD36C9A65D3E18EFB0975AB7F3D97DA5'
$cache = Join-Path $env:TEMP "lidocaine-mopac-$version"
$archive = Join-Path $cache "mopac-$version-win.zip"
$dist = Join-Path $cache "mopac-$version-win"
$exe = Join-Path $dist 'bin\mopac.exe'
New-Item -ItemType Directory -Force -Path $cache | Out-Null
if (-not (Test-Path -LiteralPath $archive)) {
    Invoke-WebRequest "https://github.com/openmopac/mopac/releases/download/v$version/mopac-$version-win.zip" -OutFile $archive
}
if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $expected) {
    throw 'MOPAC archive SHA-256 mismatch'
}
if (-not (Test-Path -LiteralPath $exe)) {
    Expand-Archive -LiteralPath $archive -DestinationPath $cache -Force
}
& python (Join-Path $PSScriptRoot 'run.py') --mopac $exe --out $OutputDirectory
if ($LASTEXITCODE -ne 0) { throw "Analysis failed with exit code $LASTEXITCODE" }
