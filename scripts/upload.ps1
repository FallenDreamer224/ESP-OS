param([string]$Port)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$arguments = @((Join-Path $root 'tools/project.py'), 'upload')
if ($Port) { $arguments += @('--port', $Port) }
& (Join-Path $root '.venv/Scripts/python.exe') @arguments
if ($LASTEXITCODE) { throw 'Upload failed; see logs/upload.txt. If needed hold BOOT during Connecting, then release when writing begins.' }
