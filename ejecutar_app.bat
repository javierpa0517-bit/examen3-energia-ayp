@echo off
REM Abre la aplicacion con doble clic, sin tener que usar la terminal.
REM Se situa en la carpeta del proyecto aunque se lance desde otro sitio.

setlocal
cd /d "%~dp0"

if not exist "core\bin\nucleo_energia.exe" (
    echo.
    echo El nucleo de calculo no esta compilado todavia.
    echo Compilelo primero con:
    echo     cd core
    echo     mingw32-make
    echo o haciendo doble clic en core\compilar.bat
    echo.
    pause
    exit /b 1
)

python app\main.py
if errorlevel 1 (
    echo.
    echo La aplicacion termino con un error. Revise el mensaje de arriba.
    pause
)
endlocal
