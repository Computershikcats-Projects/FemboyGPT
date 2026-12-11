@echo off
setlocal
cd /d "%~dp0"
title FemboyGPT Installer

where py >nul 2>&1
if %errorlevel% equ 0 (
    py -3 -m pip install -r requirements.txt
) else (
    where python >nul 2>&1
    if %errorlevel% equ 0 (
        python -m pip install -r requirements.txt
    ) else (
        echo [ERROR] Python is not installed or not in PATH!
        pause
    )
)
echo Dependencies installed!
pause
