:: SPDX-License-Identifier: GPL-3.0-or-later
:: Copyright (C) 2026 Mr-Aurevo-X

@echo off
REM Mr-Aurevo-X-LAUNCHER-ID: Mr-Aurevo-X
cd /d "%~dp0"
if not exist "host.py" (
  echo [PC Command] host.py manquant dans %cd%
  pause
  exit /b 1
)
set "PY=python"
set "PYW=pythonw"
if exist ".venv\Scripts\python.exe" (
  set "PY=.venv\Scripts\python.exe"
  set "PYW=.venv\Scripts\pythonw.exe"
) else (
  where python >nul 2>&1
  if errorlevel 1 (
    echo [PC Command] Python introuvable dans le PATH.
    pause
    exit /b 1
  )
)
REM Prefer .venv, then pythonw (no console). On failure, re-run with python to show the error.
"%PYW%" host.py %*
if errorlevel 1 (
  echo.
  echo [PC Command] Echec - relance avec console pour voir l'erreur:
  "%PY%" host.py %*
  echo.
  pause
  exit /b 1
)