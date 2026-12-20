# ASCII for Windows PowerShell 5.1. This runs in a child process only.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$mode = $args[0]
if (!$mode) { $mode = '--check'; $args = @($mode) }
if ($mode -notin @('--generate','--resume','--check','--setup','--doctor','--export-evidence','--recover-draft','--omx-check','--opencode-check')) {
    throw 'See README.md. Start with .\skill\scripts\reproduce.cmd --setup'
}
$hasKey = ![string]::IsNullOrWhiteSpace($env:UPSTAGE_API_KEY)
if ($mode -in @('--generate', '--resume')) {
    if (!$hasKey) { throw 'UPSTAGE_API_KEY is missing in this process. See README.md before generation.' }
} else {
    Remove-Item Env:UPSTAGE_API_KEY -ErrorAction SilentlyContinue
}
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONNOUSERSITE = '1'
Remove-Item Env:PYTHONHOME,Env:PYTHONPATH -ErrorAction SilentlyContinue
$env:MPLBACKEND = 'Agg'
$env:Path = "$env:Path;$env:LOCALAPPDATA\Microsoft\WindowsApps;$env:APPDATA\npm;$env:LOCALAPPDATA\Programs\OpenAI\Codex\bin"
$local = Join-Path $root '.report-env'
$venv = Join-Path $local 'venv'
$python = Join-Path $venv 'Scripts\python.exe'
$env:TEMP = $env:TMP = Join-Path $local 'tmp'
$env:MPLCONFIGDIR = Join-Path $local 'matplotlib'
$env:PIP_CACHE_DIR = Join-Path $local 'pip'
[void][IO.Directory]::CreateDirectory($env:TEMP)

function Find-ReportPython {
    # A launcher may exist without a registered 3.12 interpreter.
    $ErrorActionPreference = 'Continue'
    $candidates = @()
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($launcher) {
        $candidate = & $launcher.Source -3.12 -I -c 'import sys; print(sys.executable)' 2>$null
        if ($LASTEXITCODE -eq 0) { $candidates += $candidate }
    }
    foreach ($key in 'HKCU:\Software\Python\PythonCore\3.12\InstallPath','HKLM:\Software\Python\PythonCore\3.12\InstallPath') {
        if (Test-Path $key) { $candidates += (Get-Item $key).GetValue('ExecutablePath') }
    }
    $candidates += @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe","$env:ProgramFiles\Python312\python.exe","$env:SystemDrive\Python312\python.exe")
    $candidates += (Get-Command python.exe -All -ErrorAction SilentlyContinue).Source
    foreach ($exe in $candidates) {
        if (!$exe -or $exe -like '*\WindowsApps\python.exe' -or !(Test-Path -LiteralPath $exe -PathType Leaf)) { continue }
        & $exe -I -c 'import sys; sys.exit(not (sys.version_info[:2]==(3,12) and sys.maxsize>2**32))'
        if ($LASTEXITCODE -eq 0) { return $exe }
    }
}

function Invoke-ReportPython {
    & $python -B @args
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

if ($mode -in @('--setup','--doctor')) {
    Write-Host "Project: $root"
    Write-Host "UPSTAGE_API_KEY present: $hasKey (only needed for generation)"
    foreach ($tool in 'git.exe','node.exe','codex.exe','codex.cmd','omx.cmd','winget.exe') {
        $command = Get-Command $tool -ErrorAction SilentlyContinue
        if ($command) { Write-Host "$tool = $($command.Source)" }
    }
}
if ($mode -eq '--setup' -and !(Test-Path -LiteralPath $python)) {
    $base = Find-ReportPython
    if (!$base) {
        if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) { throw 'Install Python 3.12 x64 or Windows App Installer. See README.md.' }
        & winget.exe install --id Python.Python.3.12 --exact --source winget --scope user --accept-source-agreements --accept-package-agreements --disable-interactivity
        if ($LASTEXITCODE -ne 0) { throw 'Python installation failed. See README.md.' }
        $base = Find-ReportPython
        if (!$base) { throw 'Python 3.12 x64 unavailable. Reopen PowerShell and retry --setup.' }
    }
    & $base -I -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'Cannot create report venv. See README.md.' }
}
if (!(Test-Path -LiteralPath $python)) { throw 'No project environment. Run .\skill\scripts\reproduce.cmd --setup first.' }
$env:Path = "$(Split-Path -Parent $python);$env:Path"
if ($mode -in @('--setup','--doctor')) {
    Invoke-ReportPython -c 'import sys; print(sys.executable,sys.version); sys.exit(sys.version_info[:2]!=(3,12) or sys.maxsize<=2**32)'
    if ($mode -eq '--setup') {
        Invoke-ReportPython -m pip install --disable-pip-version-check --only-binary=:all: -r "$root\requirements.txt"
    }
    Invoke-ReportPython -m pip check
    Invoke-ReportPython "$PSScriptRoot\windows_tools.py" $mode
    Invoke-ReportPython "$PSScriptRoot\solar-organic-synthesis-report\solar_draft.py" --check
    exit 0
}
if ($mode -eq '--omx-check') { Invoke-ReportPython "$PSScriptRoot\check_omx.py"; exit 0 }
if ($mode -eq '--opencode-check') { Invoke-ReportPython "$PSScriptRoot\check_opencode.py"; exit 0 }
Invoke-ReportPython "$PSScriptRoot\reproduce.py" @args
