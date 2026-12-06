$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
& (Join-Path $root '.venv/Scripts/python.exe') (Join-Path $root 'tools/project.py') build
if ($LASTEXITCODE) { throw 'Firmware build failed; see logs/compile.txt' }
