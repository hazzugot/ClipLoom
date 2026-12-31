@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
    py -3.13 -m venv .venv 2>nul
    if errorlevel 1 (
        echo Downloading verified uv and installing Python 3.13 for Cliploom...
        powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; New-Item -ItemType Directory -Force .runtime | Out-Null; Invoke-WebRequest -UseBasicParsing 'https://files.pythonhosted.org/packages/bf/58/06a44d31faa6c149eb8ff52b5f8788a1a7ab49a99600d648c49c96d0f53d/uv-0.14.0-py3-none-win_amd64.whl' -OutFile .runtime\uv.zip; if ((Get-FileHash .runtime\uv.zip -Algorithm SHA256).Hash -ne 'bf2aa77b0798ddc74520593c4a89f37deca603761eec08a792587a934f42ecb3') { throw 'Checksum mismatch' }; Add-Type -AssemblyName System.IO.Compression.FileSystem; $zip=[IO.Compression.ZipFile]::OpenRead((Resolve-Path .runtime\uv.zip)); try { $entry=$zip.GetEntry('uv-0.14.0.data/scripts/uv.exe'); [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,(Join-Path (Resolve-Path .runtime) 'uv.exe'),$true) } finally { $zip.Dispose() }"
        if errorlevel 1 goto error
        ".runtime\uv.exe" --no-config venv --managed-python --python 3.13 --seed .venv
        if errorlevel 1 goto error
    )
)
if not exist ".venv\cliploom-2-installed" (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto error
    echo 1 > ".venv\cliploom-2-installed"
)
".venv\Scripts\python.exe" -m studio check
if errorlevel 1 goto error
if /i "%~1"=="check" exit /b 0
".venv\Scripts\python.exe" -m studio desk
if errorlevel 1 goto error
exit /b 0
:error
echo Setup stopped. Install 64-bit Python 3.13 or see docs\TROUBLESHOOTING.md.
pause
exit /b 1
