param([string]$Repo=(Join-Path $PSScriptRoot '../../../../../../synthex'),[switch]$Live,[switch]$Flash,[switch]$Lite)
$ErrorActionPreference='Stop'
$Repo=(Resolve-Path $Repo).Path
$python=Join-Path $Repo '.venv/Scripts/python.exe'
$config=Join-Path $Repo 'configs/synthex.lidocaine-gemini.yml'
if ($Lite) { $config=Join-Path $PSScriptRoot 'lite.yml' }
$entry="import sys,runpy;sys.path[:0]=['src','.venv/Lib/site-packages'];runpy.run_path('.venv/Scripts/synthex.exe',run_name='__main__')"
Push-Location $Repo
try {
    & $python -S -c $entry config validate $config
    if($LASTEXITCODE){throw 'Config validation failed'}
    & $python -S -c "import sys;sys.path[:0]=['src','.venv/Lib/site-packages'];from synthex.application import create_pipeline; print('Live pipeline imports OK')"
    if($LASTEXITCODE){throw 'Live pipeline unavailable'}
    if(!$env:GEMINI_API_KEY){$env:GEMINI_API_KEY=[Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')}
    if(!$env:GEMINI_API_KEY){throw 'GEMINI_API_KEY missing. Independent plan was not started.'}
    if(!$Live){Write-Output 'Ready. Use -Live to request a potentially billable plan.';return}
    $output=Join-Path $PSScriptRoot ('../../../../../results/lidocaine/'+[datetime]::UtcNow.ToString('yyyyMMddTHHmmssZ')+'/synthex')
    $options=@()
    if ($Flash -and $Lite) { throw 'Choose one model' }
    if ($Lite) {
        $options=@('--model','gemini-3.1-flash-lite','--strategy-count','3','--route-steps','4','--edit-rounds','0')
    }
    if ($Flash) { $options=@('--model','gemini-3.7-flash','--strategy-count','1','--edit-rounds','0') }
    & $python -S -c $entry plan 'CCN(CC)CC(=O)Nc1c(C)cccc1C' --target-id lidocaine --config $config --output $output @options
    if($LASTEXITCODE){throw 'Planning failed. Inspect the run before using it.'}
} finally {Pop-Location}
