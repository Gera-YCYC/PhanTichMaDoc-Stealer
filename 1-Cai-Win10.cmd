@echo off
setlocal
cd /d "%~dp0"
title StealerLab - Install
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File ".\scripts\Win10.ps1" -Mode Install
if errorlevel 1 (
    pause
    exit /b 1
)
pause
