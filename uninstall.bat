@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" "scripts\setup.py" --uninstall
pause
