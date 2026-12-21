@echo off
chcp 65001 >nul
setlocal
REM 只停止确认是 VocaFlash (app.main:app) 的 8301 监听进程
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8301 ^| findstr LISTENING') do (
  powershell -NoProfile -Command "$c=(Get-CimInstance Win32_Process -Filter 'ProcessId=%%a').CommandLine; if($c -match 'app.main:app'){Stop-Process -Id %%a -Force}" >nul 2>&1
)
exit /b 0
