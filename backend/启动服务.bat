@echo off
chcp 65001 >nul
cd /d "%~dp0"
title VocaFlash 后端服务 (端口 8300)

echo ============================================================
echo   VocaFlash 后端服务
echo   地址: http://127.0.0.1:8300
echo   关闭这个窗口 = 停止服务
echo ============================================================
echo.

netstat -ano | findstr ":8300" | findstr "LISTENING" >nul
if not errorlevel 1 (
    echo [!] 端口 8300 已被占用，说明服务可能已经在运行。
    echo     先关闭那个服务窗口，再运行本文件。
    echo.
    pause
    exit /b 1
)

.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8300 --log-level warning

echo.
echo 服务已停止。按任意键关闭窗口。
pause >nul
