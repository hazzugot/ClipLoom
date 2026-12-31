@echo off
setlocal
cd /d "%~dp0"
call Start.cmd check
if errorlevel 1 exit /b 1
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $ws=New-Object -ComObject WScript.Shell; foreach ($cmd in @('Start','Buffer')) { $name='Cliploom '+$cmd+'.lnk'; $path=Join-Path ([Environment]::GetFolderPath('Desktop')) $name; if (!(Test-Path $path)) { $link=$ws.CreateShortcut($path); $link.TargetPath=Join-Path $PWD.Path ($cmd+'.cmd'); $link.WorkingDirectory=$PWD.Path; $link.Save() } }"
if errorlevel 1 echo Unable to create shortcuts. You can still launch Start.cmd and Buffer.cmd.
call Start.cmd
