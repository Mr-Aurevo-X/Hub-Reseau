# Isolated runtime (Windows)

PC Command | Network is a **Windows desktop** app: a self-contained build (Python runtime bundled with PyInstaller) that renders its HTML/JS UI with the **Microsoft Edge WebView2 Runtime** (built into Windows 10/11). Some tools ask for **Administrator** rights (UAC) when they need them. A Linux Docker image cannot run it. Isolation means a **frozen Windows runtime**, not a container OS swap.

## 1. Keep a known-good installer

Each GitHub Release ships `Hub-Reseau-Setup-<version>.exe`. Keep the installer of a version that works for you: reinstalling it restores that exact build. The release also ships `SHA256SUMS.txt`: keep it with the installer to check the file before reinstalling (see `RELEASES.md`).

## 2. Windows Sandbox

Create a `.wsb` file (example):

```xml
<Configuration>
  <MappedFolders>
    <MappedFolder>
      <HostFolder>C:\path\to\folder-with-setup</HostFolder>
      <ReadOnly>true</ReadOnly>
    </MappedFolder>
  </MappedFolders>
  <LogonCommand>
    <Command>cmd.exe /c echo Run the setup from the mapped folder</Command>
  </LogonCommand>
</Configuration>
```

Run the setup inside the sandbox. Windows Sandbox includes WebView2 on current Windows builds; on older ones, install the WebView2 Runtime first.

## 3. Running from source

Use a dedicated virtual environment with the exact pins of `requirements.txt`. `Build.cmd` creates it in `.venv` (Python 3.12 or later), and `Lancer.cmd` uses it when it exists:

```bat
Build.cmd
Lancer.cmd
```

## 4. No OS-forever promise

The publisher does **not** guarantee future Windows builds. Keeping an installer + sandbox is how the app stays usable without waiting for patches.

## 5. Windows SmartScreen ("potentially unsafe")

Windows may flag the app as **potentially unsafe** or show "Windows protected your PC": official installers are **not Authenticode-signed** (no paid publisher code-signing certificate) and may lack Microsoft download reputation. That is a **SmartScreen reputation warning**, not an antivirus malware verdict. Check the installer against `SHA256SUMS.txt` from the same release. See also `TERMS.md`.
