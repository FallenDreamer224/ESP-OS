param(
 [Parameter(Mandatory=$true)][ValidateSet('Neural','Bio','Creative','Core','Vault','Capacity','Wireless','Desktop')][string]$Stage,
 [Parameter(Mandatory=$true)][ValidatePattern('^[a-zA-Z0-9-]{1,12}$')][string]$Label
)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$python=Join-Path $root '.venv/Scripts/python.exe'
$commands=@{Neural='validate_neural.py';Bio='validate_neuro_biosim.py';Creative='regress_creative05.py';Core='regress_core05.py';Vault='regress_filevault05.py';Capacity='benchmark_neural.py';Wireless='validate_neural_wifi.py';Desktop='validate_neural_desktop.py'}
# Close the desktop before CLI hardware stages. Wireless temporarily joins the owner AP and restores the PC network.
& $python (Join-Path $root ('tools/'+$commands[$Stage])) --label $Label
if ($LASTEXITCODE) { throw "Phase 0.5 $Stage validation failed; retain its evidence and choose a fresh label for a rerun." }
