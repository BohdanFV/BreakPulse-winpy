@echo off
setlocal
set "SHORTCUT_NAME=PC Balance Break Timer.lnk"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$startup=[Environment]::GetFolderPath('Startup'); $shortcut=Join-Path $startup '%SHORTCUT_NAME%'; if(Test-Path $shortcut){ Remove-Item $shortcut -Force; Write-Host 'Autostart shortcut removed:' $shortcut } else { Write-Host 'Autostart shortcut was not found.' }"

pause
