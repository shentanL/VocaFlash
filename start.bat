@echo off
chcp 65001 >nul
title VocaFlash 学习服务（可见模式）
setlocal
set "APP_DIR=%~dp0backend"
set "URL=http://127.0.0.1:8301/"

cd /d "%APP_DIR%"

REM 8301 已被占用：只终止确认是 VocaFlash 的进程，避免误杀其他服务
netstat -ano | findstr ":8301" | findstr "LISTENING" >nul
if %errorlevel%==0 (
  for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8301" ^| findstr "LISTENING"') do (
    powershell -NoProfile -Command "$c=(Get-CimInstance Win32_Process -Filter 'ProcessId=%%p').CommandLine; if($c -match 'app.main:app'){Stop-Process -Id %%p -Force}" >nul 2>&1
  )
  timeout /t 1 /nobreak >nul
)

echo.
echo  ================================================
echo     VocaFlash 正在启动...
echo     访问地址: %URL%
echo     等端口就绪后会自动打开浏览器
echo     要停止服务: 关闭那个最小化的 VocaFlashServer 窗口
echo  ================================================
echo.

start "VocaFlashServer" /min "%APP_DIR%\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8301 --log-level warning

set /a tries=0
:wait
timeout /t 1 /nobreak >nul
netstat -ano | findstr ":8301" | findstr "LISTENING" >nul
if %errorlevel%==0 goto open
set /a tries+=1
if %tries% lss 30 goto wait
echo 启动超时，请查看 VocaFlashServer 窗口的报错日志。
pause
exit /b 1

:open
start "" "%URL%"
exit /b 0
