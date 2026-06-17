@echo off
chcp 65001 >nul
title FilmoraX - Sozdat administratora
cd /d "%~dp0"

set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY ( where py >nul 2>nul && set "PY=py" )
if not defined PY ( where python3 >nul 2>nul && set "PY=python3" )
if not defined PY (
  echo [ERROR] Python ne najden. Ustanovite s https://python.org
  pause
  exit /b 1
)

echo Sozdanie administratora dlya vhoda v /admin/
echo Vvedite login, email (mozhno propustit) i parol.
echo Parol pri vvode NE viden - eto normalno.
echo.
%PY% manage.py createsuperuser
echo.
echo Gotovo. Teper mozhno vojti na http://127.0.0.1:8000/admin/
pause
