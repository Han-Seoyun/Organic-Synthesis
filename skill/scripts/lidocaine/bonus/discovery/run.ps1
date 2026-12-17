$ErrorActionPreference='Stop'
$data = Join-Path $PSScriptRoot '../../../../references/lidocaine/bonus/discovery'
$work = Join-Path $env:TEMP ('DS_Lido_' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory $work | Out-Null
Write-Output $work
Copy-Item "$data/intermediate.pdb" $work
(Get-Content -Raw "$PSScriptRoot/views.pl").Replace('__WORK__',$work.Replace('\','/')) | Set-Content "$work/views.pl" -Encoding ascii
Start-Process -FilePath 'C:\Program Files\BIOVIA\Discovery Studio 2025\bin\DiscoveryStudio2025.exe' -WindowStyle Normal -ArgumentList ('"'+$work+'\views.pl"') -WorkingDirectory $work
for ($i=0;$i -lt 60;$i++) {
    Start-Sleep 1
    if ((Test-Path "$work/discovery.log") -and (Select-String -Quiet 'front saved|Error' "$work/discovery.log")) { break }
}
Get-Content "$work/discovery.log"
foreach($name in 'xyz.csv','profile.png','back.png','front.png','discovery.log'){
    Copy-Item "$work/$name" $data
}


