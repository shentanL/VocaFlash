@echo off
title VocaFlash 学习服务（可见模式）
setlocal
set "APP_DIR=%~dp0backend"
set "URL=http://127.0.0.1:8300/"

cd /d "%APP_DIR%"

REM 8300 已被占用: 先杀旧服务再启新(保证跑最新代码, 防旧进程残留导致功能缺失)
netstat -ano | findstr ":8300" | findstr "LISTENING" >nul
if %errorlevel%==0 (
  for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8300" ^| findstr "LISTENING"') do taskkill /F /PID %%p >nul 2>&1
  timeout /t 1 /nobreak >nul
)

echo.
echo  ================================================
echo     VocaFlash 正在启动...
echo     服务地址: %URL%
echo     等端口就绪后会自动打开浏览器
echo     想停止服务: 关闭那个最小化的 VocaFlashServer 窗口
echo  ================================================
echo.

REM 最小化启动服务（可见模式；隐藏模式请用桌面快捷方式）
start "VocaFlashServer" /min "%APP_DIR%\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8300 --log-level warning

set /a tries=0
:wait
timeout /t 1 /nobreak >nul
netstat -ano | findstr ":8300" | findstr "LISTENING" >nul
if %errorlevel%==0 goto open
set /a tries+=1
if %tries% lss 30 goto wait
echo 启动超时，请检查 VocaFlashServer 窗口里的报错日志。
pause
exit /b 1

:open
start "" "%URL%"
exit /b 0
