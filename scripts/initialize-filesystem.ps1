param([string]$Port)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$arguments = @((Join-Path $root 'tools/project.py'), 'initialize-filesystem')
if ($Port) { $arguments += @('--port', $Port) }
& (Join-Path $root '.venv/Scripts/python.exe') @arguments
if ($LASTEXITCODE) { throw 'Filesystem initialization failed; see logs/filesystem-init.txt' }
