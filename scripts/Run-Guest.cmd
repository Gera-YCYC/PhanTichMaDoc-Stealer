@echo off
setlocal
title StealerLab - Win10 VM
cd /d "%~dp0"
if not exist "LAB.KEY" exit /b 1
echo Preparing offline tools inside the VM...
set "LAB_DIR=%LOCALAPPDATA%\StealerLab\runtime"
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; if ((Get-FileHash -LiteralPath 'TOOLS.ZIP').Hash -ne (Get-Content -LiteralPath 'TOOLS.SHA')) { throw 'Damaged lab CD' }; Expand-Archive -LiteralPath 'TOOLS.ZIP' -DestinationPath $env:LAB_DIR -Force"
if errorlevel 1 goto failed
"%LAB_DIR%\runtime\python.exe" -B -X utf8 -u -m scripts.win10_lab "%~dp0LAB.KEY"
if errorlevel 1 goto failed
exit /b 0
:failed
echo Check IP, VM isolation and the CD. Read docs\CAI_MAY_MOI.md on the host.
pause
exit /b 1
