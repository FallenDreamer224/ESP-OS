$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
& (Join-Path $root '.venv/Scripts/python.exe') (Join-Path $root 'tools/core_project.py') build
if ($LASTEXITCODE) { throw 'Core build failed; see logs/core-compile.txt' }
