@echo off
title Turnajovy system

where uv >nul 2>nul
if %errorlevel% neq 0 (
    echo.
    echo  Chyba: 'uv' neni nainstalovane.
    echo.
    echo  Nainstalujte ho jednim prikazem v terminalu:
    echo    winget install astral-sh.uv
    echo.
    echo  Pak zavrte toto okno a spustte start.bat znovu.
    echo.
    pause
    exit /b 1
)

echo Pripravuji zavislosti...
uv sync --quiet

start /b "" cmd /c "timeout /t 3 /nobreak >nul && start http://localhost:5000"

echo.
echo  ============================================
echo   Turnajovy system bezi na:
echo   http://localhost:5000
echo.
echo   Ukonceni: Ctrl+C nebo zavreni tohoto okna
echo  ============================================
echo.
uv run flask --app wsgi:app run
