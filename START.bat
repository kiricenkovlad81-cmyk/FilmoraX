@echo off
chcp 65001 >nul
title FilmoraX
cd /d "%~dp0"

echo ============================================
echo               FilmoraX
echo ============================================
echo.

REM ---- Find Python ----
set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY ( where py >nul 2>nul && set "PY=py" )
if not defined PY ( where python3 >nul 2>nul && set "PY=python3" )

if not defined PY (
  echo [ERROR] Python ne najden / Python not found.
  echo Ustanovite Python s https://python.org
  echo Pri ustanovke postavte galochku: Add Python to PATH
  echo.
  pause
  exit /b 1
)

echo Python: %PY%
echo.

echo [1/5] Ustanovka bibliotek / Installing libraries...
%PY% -m pip install --quiet --upgrade pip
%PY% -m pip install --quiet django pillow
if errorlevel 1 (
  echo [ERROR] Ne udalos ustanovit biblioteki. Proverte internet.
  pause
  exit /b 1
)

echo [2/5] Migracii / makemigrations...
%PY% manage.py makemigrations

echo [3/5] Baza dannyh / migrate...
%PY% manage.py migrate

echo [4/5] Nachalnye dannye / loaddata...
%PY% manage.py loaddata cinema/fixtures/initial_data.json

echo.
echo ============================================
echo  Sajt: http://127.0.0.1:8000/
echo  Admin: http://127.0.0.1:8000/admin/
echo  Chtoby ostanovit server - nazhmite Ctrl+C
echo ============================================
echo.

start "" http://127.0.0.1:8000/
%PY% manage.py runserver

echo.
echo Server ostanovlen / Server stopped.
pause
