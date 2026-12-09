@echo off
chcp 65001 >nul
title Bajalo
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo.
    echo   Falta la instalacion.
    echo   Ejecuta primero "instalar.bat" y vuelve a probar.
    echo.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" run.py

echo.
echo   El servidor se ha detenido.
echo.
pause
