# Release channels

PC Command | Network ships through the GitHub Releases of this repository:

**https://github.com/Mr-Aurevo-X/Hub-Reseau/releases**

Each release carries:

| Asset | What it is |
|:--|:--|
| `Hub-Reseau-Setup-<version>.exe` | **Recommended.** Inno Setup installer: Start-menu shortcut, uninstaller. The app is a self-contained build (PyInstaller): no Python install needed. |
| `SHA256SUMS.txt` | The SHA-256 checksum of every other file of the release. |

Since v2.1.0 only the installer is published; releases up to v2.0.6 also carried a portable `Launch-Hub-Reseau.zip`. A portable folder and zip can still be built from source (`Build.cmd`, see the README).

Updates are never installed silently: when the optional version check finds a newer release, the app tells you and you choose what to do.

## Checking a download

Compare the installer's checksum with its line in `SHA256SUMS.txt`:

```powershell
Get-FileHash .\<installer>.exe -Algorithm SHA256
```

The two values must match. If they do not, delete the file and download it again from the release
page.

## Stable

Production tags (`vX.Y.Z`) on the default branch. GitHub "Latest" non-prerelease. Use this unless you are testing.

## Beta

Prerelease tags named `*-beta.*` (GitHub prerelease flag). Expect breakage. Not for daily machines.

## Nightly / Dev

Convention only: `nightly-YYYYMMDD`. There is no automated nightly build; build from source to try the latest commit.

## Isolation

Keep the installer of a known-good version and use Windows Sandbox when you want the app to outlive host OS churn. See `ISOLATION.md`.

## Release history

- **v2.1.0**: License changed to GPL-3.0-or-later (versions 2.0.6 and earlier stay under the
  PolyForm Noncommercial License 1.0.0); source and build script in the repository. Values from
  the network or the user no longer go into PowerShell code, the local metrics API needs a
  per-session key and owns its port alone, the hub no longer lends its administrator rights to the tools,
  links and files it opens, and the About page shows the version, the license and the source link.
  The whole interface, including errors and Traffic alerts, follows the French / English choice.
  Accented text from Windows (firewall rule names, ping replies) is no longer garbled on
  non-English systems. The page can no longer call private parts of the backend or methods it
  does not use (one of them added a trusted program without confirmation).
  Removed: the packet capture (scapy, Npcap), SiteCheck (it had no interface) and launching
  other suite apps. The installer now always installs to Program Files and the app no longer
  unpacks to `%TEMP%` (folder build instead of a single exe); an older install in another
  folder must be uninstalled first. The portable zip is no longer published (it can still be built
  from source).
  The elevated app keeps the WebView2 profile in
  `%ProgramData%\Mr-Aurevo-X\Hub-Reseau\WebView2\<user SID>`, in folders only
  administrators can change, set through the WebView2 API. It no longer writes in
  `%LOCALAPPDATA%`: its settings, Traffic data, hosts backups and profiles and exports go to
  `%ProgramData%\Mr-Aurevo-X\Hub-Reseau\Data\<user SID>`, and the data of older versions is
  copied there once. "Start with Windows" is not available when the app runs as administrator.
- **v2.0.6**: clean build from a dedicated virtual environment (smaller exe, only the hub's own
  dependencies; scapy is no longer bundled, so the optional PCAP capture is unavailable in the
  Windows build). The portable zip now ships `LICENSE` and `NOTICE`. The installer refuses to
  uninstall or upgrade while the hub is still running.
- **v2.0.5**: legal texts refreshed (product "PC Command | Network"), verbatim `LICENSE` + `NOTICE`.
- **v2.0.4**: Windows installer (Inno Setup) next to the portable zip.
