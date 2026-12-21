@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo 未找到 backend\.venv，请先创建虚拟环境并安装依赖。
  exit /b 1
)
".venv\Scripts\python.exe" -m pytest tests -q --tb=short
