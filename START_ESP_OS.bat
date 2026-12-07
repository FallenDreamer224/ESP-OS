@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0.venv\Scripts\pythonw.exe" (
  echo Existing ESP OS Python environment was not found.
  exit /b 1
)
start "" "%~dp0.venv\Scripts\pythonw.exe" -m desktop.main
