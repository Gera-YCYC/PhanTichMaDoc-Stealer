@echo off
setlocal
cd /d "%~dp0"
title StealerLab - Review
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File ".\scripts\Win10.ps1" -Mode Review
if errorlevel 1 (
    pause
    exit /b 1
)
