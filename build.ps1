param(
    [string]$Python = "python",
    [string]$Dist = "",
    [string]$Work = ""
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if(-not $Dist) {$Dist=Join-Path $PSScriptRoot 'dist'}
if(-not $Work) {$Work=Join-Path $PSScriptRoot 'build'}
$Spec=Join-Path $Work 'spec'
New-Item -ItemType Directory -Force -Path $Spec | Out-Null
$buildArgs=@(
    '-m','PyInstaller','--noconfirm','--onefile','--windowed','--name','MicroclimateJournal',
    '--workpath',$Work,'--distpath',$Dist,'--specpath',$Spec,
    '--icon',(Join-Path $PSScriptRoot 'station.ico'),'--hidden-import','PyQt5.QtSvg',
    '--add-data',((Join-Path $PSScriptRoot 'main_window.ui') + ';.'), '--add-data',((Join-Path $PSScriptRoot 'table_window.ui') + ';.'),
    '--add-data',((Join-Path $PSScriptRoot 'theme.qss') + ';.'), '--add-data',((Join-Path $PSScriptRoot 'station.svg') + ';.'),(Join-Path $PSScriptRoot 'main.py')
)
& $Python @buildArgs
if($LASTEXITCODE) {throw 'PyInstaller failed'}
