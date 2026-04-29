@echo off
setlocal
cd /d "%~dp0"
set "SCRIPT=%~dp0src\pc_balance_break_timer.py"

where pyw >nul 2>nul
if %errorlevel%==0 (
    start "" pyw -3 "%SCRIPT%"
    exit /b 0
)

where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw "%SCRIPT%"
    exit /b 0
)

echo Python launcher not found.
echo Install Python 3 and enable "Add python.exe to PATH".
pause
exit /b 1
