@echo off
REM Compilacion del nucleo en un solo comando, sin necesidad de make.
REM Es el camino de respaldo: si "mingw32-make" no esta disponible, esto basta.
REM Ejecutar desde la carpeta core\ con un doble clic o desde la consola.

setlocal
cd /d "%~dp0"

if not exist bin mkdir bin

echo Compilando el nucleo de calculo con g++ (C++17)...
g++ -std=c++17 -Wall -Wextra -O2 -static ^
    src\archivo.cpp ^
    src\calculos.cpp ^
    src\json_minimo.cpp ^
    src\lector_csv.cpp ^
    src\lector_entrada.cpp ^
    src\main.cpp ^
    src\serializacion.cpp ^
    src\validacion.cpp ^
    -o bin\nucleo_energia.exe

if errorlevel 1 (
    echo.
    echo FALLO la compilacion. Revise los mensajes de g++ de arriba.
    exit /b 1
)

echo.
echo Listo: bin\nucleo_energia.exe
echo Prueba rapida con el caso de verificacion:
echo   bin\nucleo_energia.exe ..\data\caso_verificacion.csv --dt 1 --tarifa 800
endlocal
