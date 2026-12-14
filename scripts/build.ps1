#Requires -Version 5.1
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X
<#
.SYNOPSIS
  Build dist\Launch-Hub-Reseau\ (exe + _internal) and dist\Launch-Hub-Reseau.zip from a clean checkout.

.DESCRIPTION
  1. Creates .venv (gitignored) from the base Python and installs ONLY requirements.txt,
     so nothing from the global site-packages ends up in the exe.
  2. Copies the git-tracked files of ui\ and backend\ to build\stage (local logs, caches
     and settings never ship), then runs PyInstaller (--onedir --noconsole --uac-admin).
     The hub runs as administrator: a onefile build would unpack its UI to %TEMP%, a folder
     that programs without admin rights can write to. The installer puts this folder in
     Program Files instead.
  3. Regenerates THIRD_PARTY_NOTICES.md from .venv (scripts\third_party_notices.py).
  4. Packs the portable zip: the Launch-Hub-Reseau folder + version.json + LICENSE, NOTICE,
     THIRD_PARTY_NOTICES.md, TRADEMARK.md. Prefer the installer: a portable copy runs as
     administrator from a folder you can write to without admin rights.

  Then "installer\Build-Installer.ps1" turns dist\Launch-Hub-Reseau\ into the setup.

.PARAMETER Python
  Base interpreter used to create .venv. Default: "py -3.12" when available, else "python".
.PARAMETER RecreateVenv
  Delete .venv first.
.PARAMETER NoZip
  Skip the portable zip.
#>
param(
    [string]$Python = "",
    [switch]$RecreateVenv,
    [switch]$NoZip
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$OutName = "Launch-Hub-Reseau"
$Dist = Join-Path $Root "dist"
$Work = Join-Path $Root "build\pyi"
$Stage = Join-Path $Root "build\stage"
$ZipStage = Join-Path $Root "build\zipstage"
$ZipExtras = @("version.json", "LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.md", "TRADEMARK.md")

function Invoke-Native {
    param([string]$What, [string]$Exe, [string[]]$Arguments)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & $Exe @Arguments 2>&1 | ForEach-Object { "$_" } | Out-Host
    $code = $LASTEXITCODE
    $ErrorActionPreference = $prev
    if ($code -ne 0) { throw "$What failed (exit $code)" }
}

function Resolve-BasePython {
    if ($Python) { return $Python }
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3.12 -c "import sys" 2>$null
        if ($LASTEXITCODE -eq 0) { return (& py -3.12 -c "import sys; print(sys.executable)").Trim() }
    }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    throw "Python 3 not found (install Python 3.12 or pass -Python C:\path\python.exe)."
}

# ---- venv -----------------------------------------------------------------------------
$venv = Join-Path $Root ".venv"
$venvPy = Join-Path $venv "Scripts\python.exe"
if ($RecreateVenv -and (Test-Path -LiteralPath $venv)) { Remove-Item -LiteralPath $venv -Recurse -Force }
if (-not (Test-Path -LiteralPath $venvPy)) {
    $base = Resolve-BasePython
    Write-Host ">> venv from $base"
    Invoke-Native "venv creation" $base @("-m", "venv", $venv)
}
Invoke-Native "pip install" $venvPy @("-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", (Join-Path $Root "requirements.txt"))

# ---- stage tracked sources --------------------------------------------------------------
foreach ($d in @($Stage, $ZipStage)) {
    if (Test-Path -LiteralPath $d) { Remove-Item -LiteralPath $d -Recurse -Force }
}
foreach ($sub in @("ui", "backend")) {
    $tracked = @(& git -C $Root ls-files -- $sub)
    if ($LASTEXITCODE -ne 0 -or $tracked.Count -eq 0) { throw "git ls-files found nothing under $sub (build from a git checkout)" }
    foreach ($rel in $tracked) {
        $src = Join-Path $Root $rel
        if (-not (Test-Path -LiteralPath $src -PathType Leaf)) { continue }
        $dst = Join-Path $Stage $rel
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst) | Out-Null
        Copy-Item -LiteralPath $src -Destination $dst -Force
    }
}

# ---- Version resource (Windows "Details" tab of the exe), generated from version.json ----
function New-VersionFile {
    $tag = [string]((Get-Content -LiteralPath (Join-Path $Root "version.json") -Raw | ConvertFrom-Json).tag)
    $parts = @(($tag.TrimStart("v") -split "[.-]") | Select-Object -First 3 | ForEach-Object { [int]$_ })
    while ($parts.Count -lt 4) { $parts += 0 }
    $tuple = ($parts -join ", ")
    $dotted = ($parts -join ".")
    New-Item -ItemType Directory -Force -Path $Work | Out-Null
    $path = Join-Path $Work "version-info.txt"
    $text = @"
VSVersionInfo(
  ffi=FixedFileInfo(filevers=($tuple), prodvers=($tuple), mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'Mr-Aurevo-X'),
      StringStruct('FileDescription', 'PC Command | Network'),
      StringStruct('FileVersion', '$dotted'),
      StringStruct('InternalName', '$OutName'),
      StringStruct('LegalCopyright', 'Copyright (C) 2026 Mr-Aurevo-X. GPL-3.0-or-later.'),
      StringStruct('OriginalFilename', '$OutName.exe'),
      StringStruct('ProductName', 'PC Command | Network'),
      StringStruct('ProductVersion', '$dotted'),
      StringStruct('Comments', 'Source: https://github.com/Mr-Aurevo-X/Hub-Reseau')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"@
    # No BOM: PyInstaller evaluates this file as Python.
    [IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))
    return $path
}

# ---- PyInstaller ------------------------------------------------------------------------
$pyiArgs = @(
    "-m", "PyInstaller",
    "--noconfirm", "--clean",
    "--onedir", "--noconsole", "--uac-admin", "--noupx",
    "--name", $OutName,
    "--paths", $Root,
    "--paths", (Join-Path $Root "backend"),
    "--add-data", ("{0};ui" -f (Join-Path $Stage "ui")),
    "--add-data", ("{0};backend" -f (Join-Path $Stage "backend")),
    "--add-data", ("{0};." -f (Join-Path $Root "version.json")),
    "--hidden-import", "webview",
    "--hidden-import", "clr",
    "--collect-all", "webview",
    "--icon", (Join-Path $Root "ui\brand-icon.ico"),
    "--version-file", (New-VersionFile),
    "--distpath", $Dist,
    "--workpath", $Work,
    "--specpath", $Work
)
# Build-time packages pulled in by pywebview's hook folder: never ship them.
foreach ($mod in @("PyInstaller", "_pyinstaller_hooks_contrib", "altgraph", "pefile", "ordlookup", "setuptools", "pkg_resources")) {
    $pyiArgs += @("--exclude-module", $mod)
}
$pyiArgs += (Join-Path $Root "host.py")

$env:PYINSTALLER_CONFIG_DIR = Join-Path $Work "config"
Invoke-Native "PyInstaller" $venvPy $pyiArgs
$appOut = Join-Path $Dist $OutName
$exe = Join-Path $appOut "$OutName.exe"
if (-not (Test-Path -LiteralPath $exe)) { throw "Expected output missing: $exe" }
$appSize = (Get-ChildItem -LiteralPath $appOut -Recurse -File | Measure-Object -Property Length -Sum).Sum
Write-Host ("OK {0} ({1:N1} MB)" -f $appOut, ($appSize / 1MB))

Invoke-Native "third-party notices" $venvPy @((Join-Path $PSScriptRoot "third_party_notices.py"))

# ---- portable zip ----------------------------------------------------------------------
if (-not $NoZip) {
    $zipApp = Join-Path $ZipStage $OutName
    New-Item -ItemType Directory -Force -Path $ZipStage | Out-Null
    Copy-Item -LiteralPath $appOut -Destination $ZipStage -Recurse -Force
    foreach ($name in $ZipExtras) {
        $src = Join-Path $Root $name
        if (-not (Test-Path -LiteralPath $src)) { throw "$name missing: it must ship in the zip" }
        Copy-Item -LiteralPath $src -Destination $zipApp -Force
    }
    $zip = Join-Path $Dist "$OutName.zip"
    if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
    Compress-Archive -Path (Join-Path $ZipStage "*") -DestinationPath $zip -CompressionLevel Optimal
    Write-Host ("OK {0}" -f $zip)
}
