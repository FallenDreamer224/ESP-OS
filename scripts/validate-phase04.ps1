param([ValidateSet('host','core','filevault','creative','edges','benchmark','wireless','desktop')][string]$Stage='host', [string]$Label='acceptance04')
$ErrorActionPreference='Stop'
$taskRoot=Split-Path $PSScriptRoot -Parent
Set-Location $taskRoot
$taskPython=Join-Path $taskRoot '.venv\Scripts\python.exe'
switch($Stage) {
 'host' { & $taskPython -m pytest tests -q }
 'core' { & $taskPython tools/regress_core04.py --cycles 30 --soak 180 }
 'filevault' { & $taskPython tools/regress_filevault04.py }
 'creative' { & $taskPython tools/validate_creative.py --label $Label --images 100 --soak 60 }
 'edges' { & $taskPython tools/validate_creative_edges.py }
 'benchmark' { & $taskPython tools/benchmark_creative.py --label $Label }
 'wireless' { & $taskPython tools/validate_creative_wifi.py }
 'desktop' { & $taskPython tools/validate_creative_desktop.py --label $Label }
}
exit $LASTEXITCODE
