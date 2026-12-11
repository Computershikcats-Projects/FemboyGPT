@echo off
setlocal
cd /d "%~dp0"
title FemboyGPT ClearDB

del /f /q users users.bak users.dat users.dir users.db 2>nul
del /f /q groups groups.bak groups.dat groups.dir groups.db 2>nul
del /f /q tokens tokens.bak tokens.dat tokens.dir tokens.db 2>nul
del /f /q *.log 2>nul

echo Database and logs cleared successfully!
pause
