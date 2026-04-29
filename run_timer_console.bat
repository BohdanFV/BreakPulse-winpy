@echo off
setlocal
cd /d "%~dp0"
set "SCRIPT=%~dp0src\pc_balance_break_timer.py"

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%SCRIPT%"
    pause
    exit /b %errorlevel%
)

where python >nul 2>nul
if %errorlevel%==0 (
    python "%SCRIPT%"
    pause
    exit /b %errorlevel%
)

echo Python not found.
echo Install Python 3 and enable "Add python.exe to PATH".
pause
exit /b 1
