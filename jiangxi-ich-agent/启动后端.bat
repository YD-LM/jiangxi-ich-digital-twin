@echo off
chcp 65001 >nul
title 江西非遗智能体 - 后端服务
cd /d "%~dp0backend"
echo ============================================
echo   江西非遗智能体后端服务
echo   端口: 8000
echo   关闭此窗口将停止服务
echo ============================================
echo.
python app.py
pause
