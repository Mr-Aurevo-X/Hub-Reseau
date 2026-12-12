# Privacy — PC Command | Network

This page describes exactly what PC Command | Network (repository `Mr-Aurevo-X/Hub-Reseau`) sends over the network, what it stores on your PC, and how to remove it.

## Summary

- The publisher (Mr-Aurevo-X) runs **no server** for this app and receives **no data** from it.
- There is **no telemetry**, no analytics, no crash reporting and no account.
- Everything runs on your PC. The network is only used for the items listed below.
- Any connection to the internet reveals at least your **public IP address** to the server that is contacted, plus normal HTTP data (time of the request, User-Agent).

## Network connections

### Made automatically

| When | Host | What is sent | How to turn it off |
|------|------|--------------|--------------------|
| Each time the app starts | `api.github.com` | A request for the latest release of `Mr-Aurevo-X/Hub-Reseau`, with a User-Agent that names the app and its version. Nothing is downloaded: if a newer version exists, a banner offers to open the release page in your browser. | About → untick the update check, or set `"checkGithubUpdates": false` in `%LOCALAPPDATA%\Mr-Aurevo-X\user-settings.json`. |

### Made only if you turn them on (Traffic → reputation lookups, off by default)

| Host | What is sent | Notes |
|------|--------------|-------|
| `urlhaus-api.abuse.ch` | The host name or IP address being checked. | Once reputation lookups are on, Traffic checks each **new remote host** it sees in your connections automatically, and any host you check by hand. Results are cached locally. |
| `api.abuseipdb.com` | The IPv4 address being checked and **your own AbuseIPDB API key**. | Only if you entered an API key. |

### Made only when you start them

| Feature | Host contacted |
|---------|----------------|
| Ping, traceroute, TCP port test, DNS resolution | The host or IP address you type. |
| DNS presets (NetAdmin) | No request by the app itself, but it sets the Windows DNS servers to the provider you choose (Cloudflare, Google or Quad9). From then on, **all** DNS queries of your PC go to that provider, until you change it back. |

### Opened in your browser (the app sends nothing itself)

`github.com` (source code, releases), `discord.com` (contact), and for a host shown in Traffic: `virustotal.com`, `talosintelligence.com`, `abuseipdb.com`, `urlhaus.abuse.ch`. These sites apply their own privacy policies.

### Local only

- The dashboard reads live metrics from a small server bound to `127.0.0.1` (this PC only). It needs a random key created at each start, so other programs and web pages cannot read it.
- The interface is shown by Microsoft Edge WebView2 in private mode: cookies and site storage are not kept between runs. Its working folder is `C:\ProgramData\Mr-Aurevo-X\Hub-Reseau\WebView2\<your user SID>\` for the installed app, which runs as administrator (only administrators can change the folders on the way; WebView2 itself writes inside the last one). That folder holds no cookies or site storage and is kept between runs; to erase it, close the app and delete `C:\ProgramData\Mr-Aurevo-X\Hub-Reseau\` as administrator. Run without administrator rights (from source), the folder is `%LOCALAPPDATA%\Mr-Aurevo-X\Hub-Reseau\WebView2\`, removed when the app closes.

## What is stored on your PC

| Location | Content |
|----------|---------|
| `%LOCALAPPDATA%\Mr-Aurevo-X\user-settings.json` | Language, accent colour, theme, update check on/off. Shared with other Mr-Aurevo-X apps. |
| `%LOCALAPPDATA%\Mr-Aurevo-X\RoadWay-X\` | Traffic data: alert settings and history, rules, blocklist, trusted hosts, reputation settings and cache, `secrets.json` (your AbuseIPDB key, stored **in plain text**), and the optional GeoLite2 database you add. |
| `%LOCALAPPDATA%\Mr-Aurevo-X\hosts-backups\` and `hosts-profiles\` | Backups of your `hosts` file made before each change, and saved hosts profiles. |
| `%LOCALAPPDATA%\PCCommand\` | Version metadata left by older versions. This version only reads it. |
| `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\` | A shortcut, only if you turn on "start with Windows" in Traffic. |
| `%TEMP%\netmap-connections-*.csv`, `%TEMP%\traffic-*` or a path you choose | Exports you request. |

Changes the app makes to Windows **only when you confirm them**: the `hosts` file, DNS servers, firewall rules, IP and Winsock reset, ending a process, user proxy variables (`HTTP_PROXY`, `HTTPS_PROXY`, `NO_PROXY`). WifiKey only displays Wi-Fi keys that Windows already stores; it does not copy them elsewhere.

## How to remove everything

1. Undo system changes you made with the app (DNS, hosts, firewall rules, proxy variables) from the app itself, or from Windows settings. Your `hosts` backups are in `%LOCALAPPDATA%\Mr-Aurevo-X\hosts-backups\`.
2. Uninstall the app from Windows Settings → Apps (installer version), or delete the `Launch-Hub-Reseau` folder (portable version).
3. Delete `%LOCALAPPDATA%\Mr-Aurevo-X\RoadWay-X\`, `%LOCALAPPDATA%\Mr-Aurevo-X\hosts-backups\`, `%LOCALAPPDATA%\Mr-Aurevo-X\hosts-profiles\` and `%LOCALAPPDATA%\PCCommand\` (and `%LOCALAPPDATA%\Mr-Aurevo-X\SiteCheck\`, an empty folder made by earlier versions).
4. If you use no other Mr-Aurevo-X app, also delete `%LOCALAPPDATA%\Mr-Aurevo-X\`.
5. Delete the startup shortcut if you created one, and any CSV export you saved.

## Contact

Questions: open an issue on https://github.com/Mr-Aurevo-X/Hub-Reseau/issues. Security problems: see [SECURITY.md](SECURITY.md).
