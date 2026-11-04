@echo off
net session >nul 2>&1
if %errorlevel% neq 0 (
  echo Requesting administrator rights, please click YES on the UAC prompt...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0sogou_ad_restore.ps1"
echo.
pause
