@echo off
setlocal
REM 停止 8300 端口的 VocaFlash 服务
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8300 ^| findstr LISTENING') do taskkill /F /PID %%a >nul 2>&1
exit /b 0
