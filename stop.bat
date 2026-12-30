@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" "scripts\launch.py" --stop || (pause & exit /b 1)
rem Yazi okunsun diye pencere birkac saniye acik kalir.
"%SystemRoot%\System32\timeout.exe" /t 4 >nul 2>nul
exit /b 0
