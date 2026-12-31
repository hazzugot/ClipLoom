@echo off
setlocal
cd /d "%~dp0"
call Start.cmd check
if errorlevel 1 exit /b 1
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $ws=New-Object -ComObject WScript.Shell; $path=Join-Path ([Environment]::GetFolderPath('Desktop')) 'Cliploom.lnk'; if (Test-Path $path) { Copy-Item $path ($path+'.'+[DateTime]::Now.Ticks+'.bak') }; $link=$ws.CreateShortcut($path); $link.TargetPath=Join-Path $PWD.Path '.venv\Scripts\pythonw.exe'; $link.WorkingDirectory=$PWD.Path; $link.Arguments='-m studio desk'; $link.Save()"
if errorlevel 1 (
    echo Use Start.cmd to run Cliploom.
    pause
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" -m studio desk
