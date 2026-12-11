@echo off
setlocal
cd /d "%~dp0"
title FemboyGPT

where py >nul 2>&1
if %errorlevel% equ 0 (
    py -3 run.py
) else (
    where python >nul 2>&1
    if %errorlevel% equ 0 (
        python run.py
    ) else (
        echo [ERROR] Python is not installed or not in PATH!
        echo Please install Python 3.10+ from https://www.python.org/
        pause
    )
)
if %errorlevel% neq 0 pause
