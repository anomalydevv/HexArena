@echo off
rem Evrensel HEX ARENA baslatici: gercek Python'u bulur, raylib'i gerekirse
rem kurar ve oyunu calistirir. WindowsApps sahte python kisayollarini atlar.
setlocal EnableExtensions
cd /d "%~dp0"

set "PY="
call :try_py
if not defined PY call :try_python
if not defined PY call :try_python3
if not defined PY call :try_common
if not defined PY goto :nopython

%PY% -c "import sys; raise SystemExit(0 if sys.version_info[0] >= 3 else 1)" >nul 2>nul
if errorlevel 1 goto :nopython

%PY% -c "import raylib" >nul 2>nul
if not errorlevel 1 goto :launch

echo raylib kuruluyor, lutfen bekleyin...
%PY% -m pip install --user --quiet raylib >nul 2>nul
if errorlevel 1 %PY% -m pip install --user --quiet raylib
%PY% -c "import raylib" >nul 2>nul
if errorlevel 1 (
  echo.
  echo raylib otomatik kurulamadi. Okul/ev bilgisayarinda internet yoksa
  echo once internetli bir bilgisayarda "pip install raylib" calistirin.
  echo.
  pause
  exit /b 1
)

:launch
%PY% main.py
if errorlevel 1 pause
exit /b 0

:try_py
where py >nul 2>nul || exit /b
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 ( set "PY=py -3" & exit /b )
py -c "import sys" >nul 2>nul
if not errorlevel 1 ( set "PY=py" & exit /b )
exit /b

:try_python
where python >nul 2>nul || exit /b
call :pick_from_where python
exit /b

:try_python3
where python3 >nul 2>nul || exit /b
call :pick_from_where python3
exit /b

:pick_from_where
for /f "delims=" %%P in ('where %1 2^>nul') do (
  echo %%P | find /i "WindowsApps" >nul
  if errorlevel 1 (
    "%%~P" -c "import sys" >nul 2>nul
    if not errorlevel 1 ( set PY="%%~P" & exit /b )
  )
)
exit /b

:try_common
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python*") do call :test_exe "%%~D\python.exe"
if defined PY exit /b
for /d %%D in ("%ProgramFiles%\Python*") do call :test_exe "%%~D\python.exe"
if defined PY exit /b
for /d %%D in ("%ProgramFiles(x86)%\Python*") do call :test_exe "%%~D\python.exe"
if defined PY exit /b
for /d %%D in ("C:\Python*") do call :test_exe "%%~D\python.exe"
exit /b

:test_exe
if not exist "%~1" exit /b
"%~1" -c "import sys" >nul 2>nul
if not errorlevel 1 set PY="%~1"
exit /b

:nopython
echo.
echo Python 3 bulunamadi.
echo https://www.python.org/downloads/ adresinden Python 3 kurun
echo ve "Add Python to PATH" secenegini isaretleyin.
echo.
pause
exit /b 1
