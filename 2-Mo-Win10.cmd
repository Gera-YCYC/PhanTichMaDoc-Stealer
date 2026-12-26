@echo off
setlocal
cd /d "%~dp0"
title StealerLab - Open
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File ".\scripts\Win10.ps1" -Mode Open
if errorlevel 1 (
    pause
    exit /b 1
)
