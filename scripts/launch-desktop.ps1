$root=Split-Path $PSScriptRoot -Parent
Push-Location $root
try { & (Join-Path $root '.venv/Scripts/python.exe') -m desktop.main }
finally { Pop-Location }
