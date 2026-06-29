@echo off
chcp 65001 >nul
title Pali Translator - Pali-Thai Dictionary
cd /d "%~dp0"

set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY where py >nul 2>nul && set "PY=py"

if not defined PY (
  echo Python not found. Please install Python first.
  echo Download: https://www.python.org/downloads/
  echo.
  pause
  exit /b 1
)

echo Starting Pali-Thai Dictionary...
echo Keep this window open while using the app. Close it when done.
echo.
%PY% server.py
echo.
echo Server stopped.
pause
