@echo off
chcp 65001 >nul
net session >nul 2>&1
if %errorlevel% neq 0 (
  echo Requesting administrator rights, please click YES on the UAC prompt...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
echo Running with administrator rights...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0sogou_ad_clean.ps1"
echo.
pause
