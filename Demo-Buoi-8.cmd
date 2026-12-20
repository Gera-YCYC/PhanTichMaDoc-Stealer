@echo off
setlocal
cd /d "%~dp0"
title StealerLab - Demo buoi 8
echo.
echo   STEALERLAB  /  DEMO BUOI 8
echo   Phan tich tinh .NET va Python - ReAct - Qwen3 8B
echo.
echo   1. Bat quay man hinh truoc khi nhan Enter.
echo   2. Theo doi VMware khoi dong va cho web mo.
echo   3. Chon mau tren web, bam Chay dieu tra.
echo   4. Dung nut Tat lab tren web khi quay xong.
echo.
set /p "demoReady=  Nhan Enter de bat dau khoi dong lab... "
powershell.exe -NoProfile -File ".\scripts\Start-Web.ps1" -ShowVM
if errorlevel 1 (
    echo Kiem tra thong bao phia tren.
    pause
    exit /b 1
)
