# PC Command | Network

A local network toolbox for Windows: adapters, hosts file, firewall and DNS; live connections, ping and port checks; live traffic with alerts; Wi-Fi profiles. Everything runs on your PC, with a confirmation before anything changes.

[![Latest release](https://img.shields.io/github/v/release/MrAurevo/Hub-Reseau?style=flat-square&label=&color=e53935)](https://github.com/MrAurevo/Hub-Reseau/releases/latest)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue?style=flat-square)](LICENSE)
![Platform: Windows 10/11](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-informational?style=flat-square)

![PC Command | Network: the Home screen](docs/screenshots/ui.png)

## Features

- **Home**: download and upload rates, established TCP connections and network adapters, read-only.
- **NetAdmin**: IP address renewal and Winsock reset, hosts file editor with backups and profiles, Windows Firewall rules (turn on or off), DNS servers with presets (Cloudflare, Google, Quad9 or DHCP) and DNS cache flush.
- **NetMap**: TCP and UDP connections with their process, ping and traceroute, TCP port check, CSV export, proxy settings, shared folders.
- **Traffic**: live connections per process (open the folder or end the process), questions about new remote hosts ("Decide"), alerts, block rules in Windows Firewall, DNS activity. Reputation lookups (URLhaus, AbuseIPDB) are off until you turn them on.
- **WifiKey**: saved Wi-Fi profiles and their keys.
- Every action that changes the system (hosts, DNS, firewall, IP address renewal, Winsock reset, proxy, ending a process) asks for confirmation first.
- French and English interface, chosen in the app.
- No account, no telemetry. The app's only local server listens on `127.0.0.1` and needs a per-session key.

## Download

Get the latest version from [Releases](https://github.com/MrAurevo/Hub-Reseau/releases/latest):

- **`Hub-Reseau-Setup-<version>.exe`**: the installer, recommended. It asks for administrator rights, installs to `C:\Program Files\Hub-Reseau\` (always there: a folder that programs without administrator rights cannot change) and adds a Start menu shortcut (desktop shortcut optional). Uninstall it from Windows Settings › Apps. To update, run the newer installer: a running copy is closed first and your settings are kept.
Only the installer is published. Releases up to v2.0.6 also carried a portable `Launch-Hub-Reseau.zip`; you can still build one from source (below). **Use the installer if you can:** the app runs as administrator, and a portable copy sits in a folder that any program of your session can change, so a malicious program could alter it to get administrator rights.

Check the download against the SHA-256 published with the release:

```powershell
Get-FileHash .\Hub-Reseau-Setup-2.1.0.exe -Algorithm SHA256
```

```bash
sha256sum Hub-Reseau-Setup-2.1.0.exe
```

The app needs the Microsoft Edge WebView2 runtime, which Windows 10 and 11 normally include; if it is missing, install the Evergreen WebView2 Runtime from Microsoft.

> [!NOTE]
> **SmartScreen or antivirus warning?** The app is not code-signed, so Windows SmartScreen may warn about an unknown publisher, and an antivirus may flag it by mistake (false positive). Check that the file comes from the [releases](https://github.com/MrAurevo/Hub-Reseau/releases) and that its SHA-256 matches the one published there, then choose "More info" › "Run anyway". If it does not match, do not run it. Never turn off your antivirus for it: when in doubt, build it from source.

Requirements: Windows 10 or 11, 64-bit. The app runs as administrator, because most network tools need it.

## Privacy

- No telemetry, no account, no analytics.
- On its own, the app contacts only `api.github.com`, once at startup, to see whether a newer release exists. Turn it off in **About**.
- The Traffic reputation lookups send a remote host or IP address to `urlhaus-api.abuse.ch` and, with your own key, to `api.abuseipdb.com`, only after you turn them on.
- Ping, traceroute, port checks and DNS presets contact only the targets you choose.
- Settings and data stay on this PC. The installed app runs as administrator and keeps them under `C:\ProgramData\Mr-Aurevo-X\Hub-Reseau\Data\<your user SID>\`, which only administrators can change; it never writes in `%LOCALAPPDATA%`. Your AbuseIPDB key, if you add one, is stored there in plain text.

Every host and every file is listed in [PRIVACY.md](PRIVACY.md), with how to remove everything.

## Build from source

You need Windows 10 or 11, Python 3.12 or later (64-bit) and, for the installer, [Inno Setup 6](https://jrsoftware.org/isinfo.php).

```powershell
.\Build.cmd
```

This creates `.venv` from `requirements.txt`, then builds `dist\Launch-Hub-Reseau\` (the app folder) and `dist\Launch-Hub-Reseau.zip` with PyInstaller, and regenerates `THIRD_PARTY_NOTICES.md`. Add the installer:

```powershell
.\Build.cmd setup
```

It lands in `dist\Hub-Reseau-Setup-<version>.exe`. Options (another Python, a fresh `.venv`, no zip): `Get-Help .\scripts\build.ps1 -Detailed`.

Run from source and run the tests:

```powershell
.\Lancer.cmd
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m pytest -q tests
.\.venv\Scripts\ruff check .
```

More: [RELEASES.md](RELEASES.md), [ISOLATION.md](ISOLATION.md).

## Support the project

If the app saves you time, you can support the author: https://mraurevo.com/#support. Donations are voluntary, not a license fee, and buy no support, update or right; see [TERMS.md](TERMS.md).

## Security

Please report vulnerabilities privately: see [SECURITY.md](SECURITY.md).

## Contributing

Issues are welcome (bugs, ideas); pull requests are not accepted. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Disclaimer

> [!IMPORTANT]
> **Provided as is, without warranty of any kind.** You use it at your own risk. To the extent permitted by law, the author is not liable for any damage or loss of data.
>
> **The only official downloads are the [releases of this repository](https://github.com/MrAurevo/Hub-Reseau/releases).** The author is not responsible for copies, modified versions or downloads offered anywhere else.

## License

PC Command | Network is free software under the GNU General Public License, version 3 or later: GPL-3.0-or-later, see [LICENSE](LICENSE). Third-party components are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); name and logo in [TRADEMARK.md](TRADEMARK.md).

Versions 2.0.6 and earlier were released under the PolyForm Noncommercial License 1.0.0 and stay under that licence.

---

https://mraurevo.com
