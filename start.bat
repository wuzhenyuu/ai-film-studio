@echo off
title AI Film Studio
color 0A

echo.
echo ================================================
echo   AI Film Studio - Service Console
echo ================================================
echo.
echo   URL: http://127.0.0.1:5000
echo   WebSocket: ws://127.0.0.1:5000
echo.
echo ================================================
echo   Press Ctrl+C to stop
echo ================================================
echo.

cd /d "%~dp0"

if not exist "venv312\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found!
    pause
    exit /b 1
)

venv312\Scripts\python.exe app.py

echo.
echo ================================================
echo   Service stopped
echo ================================================
pause