@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
    echo Run Start.cmd first.
    pause
    exit /b 1
)
echo This installs the optional offline English voice in your data folder.
echo Read the model notes in README.md before continuing.
choice /m "Download the model and voice dependencies"
if errorlevel 2 exit /b 0
".venv\Scripts\python.exe" -m studio voice-setup
if errorlevel 1 (
    echo Installation stopped. See docs\TROUBLESHOOTING.md.
    pause
    exit /b 1
)
echo Restart Cliploom or click Refresh to enable George.
pause
