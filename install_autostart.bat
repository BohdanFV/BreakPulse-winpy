@echo off
setlocal
cd /d "%~dp0"
set "SHORTCUT_NAME=PC Balance Break Timer.lnk"
set "TARGET=%~dp0run_timer.bat"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$startup=[Environment]::GetFolderPath('Startup'); $shortcut=Join-Path $startup '%SHORTCUT_NAME%'; $shell=New-Object -ComObject WScript.Shell; $s=$shell.CreateShortcut($shortcut); $s.TargetPath='%TARGET%'; $s.WorkingDirectory='%~dp0'; $s.Description='Start PC Balance Break Timer'; $s.Save(); Write-Host 'Autostart shortcut created:' $shortcut"

pause
