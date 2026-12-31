@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
call Start.cmd check
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m studio buffer
pause
