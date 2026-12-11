:: Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
:: SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
:: Author: Mr-Aurevo-X

@echo off
REM Builds Launch-Hub-Reseau.exe via the shared tree script (PyInstaller onefile, UAC admin),
REM copies it to dist\. "Build.cmd setup" also builds dist\Hub-Reseau-Setup-<version>.exe
REM (Inno Setup 6, DevTreeTemplates/installer).
cd /d "%~dp0"
set "TREE_SCRIPT=%~dp0..\..\scripts\Build-PCCommand-Binaries.ps1"
if not exist "%TREE_SCRIPT%" (
  echo Build script introuvable: %TREE_SCRIPT%
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%TREE_SCRIPT%" -Hub Reseau
if errorlevel 1 (
  echo Build failed.
  exit /b 1
)
if not exist "dist" mkdir "dist"
copy /Y "%~dp0..\..\_artifacts\hub-ship\Launch-Hub-Reseau.exe" "dist\Launch-Hub-Reseau.exe" >nul
if errorlevel 1 (
  echo Build failed: Launch-Hub-Reseau.exe missing in _artifacts\hub-ship.
  exit /b 1
)
echo OK: dist\Launch-Hub-Reseau.exe
REM Optional: "Build.cmd setup" also builds dist\Hub-Reseau-Setup-<version>.exe (Inno Setup 6, DevTreeTemplates/installer)
if /i "%~1"=="setup" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\Build-Installer.ps1"
  if errorlevel 1 exit /b 1
)
