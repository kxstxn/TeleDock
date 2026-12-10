@echo off
setlocal
cd /d "%~dp0"
title TeleDock

where python >nul 2>nul
if errorlevel 1 goto trypy
python teledock.py
goto end

:trypy
where py >nul 2>nul
if errorlevel 1 goto nopython
py -3 teledock.py
goto end

:nopython
echo.
echo  Python was not found on PATH.
echo  Install Python 3.9+ from https://www.python.org/downloads/
echo  and make sure "Add python.exe to PATH" is checked.
echo.
pause
exit /b 1

:end
if errorlevel 1 pause
