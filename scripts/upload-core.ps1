param([string]$Port)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$arguments=@((Join-Path $root 'tools/core_project.py'),'upload')
if ($Port) { $arguments+=@('--port',$Port) }
& (Join-Path $root '.venv/Scripts/python.exe') @arguments
if ($LASTEXITCODE) { throw 'Core upload failed; close serial clients and see logs/core-upload.txt' }
