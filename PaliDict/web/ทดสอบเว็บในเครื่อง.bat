@echo off
chcp 65001 >nul
title Pali Dict (Web) - local test
cd /d "%~dp0"

set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY where py >nul 2>nul && set "PY=py"
if not defined PY (
  echo Python not found. Please install Python first.
  pause
  exit /b 1
)

echo Serving the web app at http://127.0.0.1:8770
echo Opening browser... (close this window when done)
start "" http://127.0.0.1:8770/
%PY% -m http.server 8770
pause
