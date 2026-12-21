@echo off
cd /d "%~dp0"
echo Nhan Ctrl+C de dung may chu.
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0start.ps1" %*
pause
