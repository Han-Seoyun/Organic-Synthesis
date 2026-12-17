param([switch]$Live,[ValidateSet('pi','feynman','opencode')][string]$Only)
$ErrorActionPreference = 'Stop'
$arguments = @('-B', (Join-Path $PSScriptRoot 'compare.py'))
if ($Live) {
    $saved = [Environment]::GetEnvironmentVariable('UPSTAGE_API_KEY','User')
    if (!$env:UPSTAGE_API_KEY -and $saved) { $env:UPSTAGE_API_KEY = $saved }
    if (!$env:UPSTAGE_API_KEY) { throw 'UPSTAGE_API_KEY missing' }
    $arguments += '--live'
}
if ($Only) { $arguments += @('--only',$Only) }
& python @arguments
if ($LASTEXITCODE) { throw 'Check results/lidocaine/harness for transport or scoring failures.' }
