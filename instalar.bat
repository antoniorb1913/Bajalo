@echo off
chcp 65001 >nul
title Instalar Bajalo
cd /d "%~dp0"

echo.
echo   Instalando Bajalo. Esto solo hay que hacerlo una vez.
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo   No se ha encontrado Python en este ordenador.
    echo   Instalalo desde https://www.python.org/downloads/
    echo   y marca la casilla "Add python.exe to PATH".
    echo.
    pause
    exit /b 1
)

echo   Creando el entorno...
python -m venv .venv
if errorlevel 1 goto :error

echo   Descargando componentes...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :error

echo.
echo   Listo. Ya puedes abrir "iniciar.bat".
echo.
pause
exit /b 0

:error
echo.
echo   Ha habido un error durante la instalacion.
echo   Copia este mensaje y pasalo para revisarlo.
echo.
pause
exit /b 1
