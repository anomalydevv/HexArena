@echo off
setlocal
cd /d "%~dp0"

set "PY=python"
where python >nul 2>nul
if errorlevel 1 (
    where py >nul 2>nul
    if errorlevel 1 (
        echo.
        echo Python bulunamadi. https://www.python.org/downloads/ adresinden
        echo Python 3 kurun ve tekrar deneyin.
        echo.
        pause
        exit /b 1
    )
    set "PY=py -3"
)

%PY% -c "import raylib" >nul 2>nul
if errorlevel 1 (
    echo raylib kuruluyor, lutfen bekleyin...
    %PY% -m pip install --user --quiet raylib
    if errorlevel 1 (
        echo.
        echo raylib kurulamadi. Internetsiz bilgisayarda once:
        echo    pip install raylib
        echo komutunu calistirin.
        echo.
        pause
        exit /b 1
    )
)

%PY% main.py
if errorlevel 1 pause
