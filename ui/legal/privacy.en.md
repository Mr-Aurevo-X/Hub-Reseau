Privacy — PC Command | Network

No telemetry, no analytics, no account. The publisher runs no server for this app and receives no data from it. Any internet connection reveals at least your public IP address to the server contacted.

Automatic connection
- At each start: api.github.com, to check the latest release (nothing is downloaded). Turn it off with the option above.

Only if you turn them on (Traffic, reputation lookups, off by default)
- urlhaus-api.abuse.ch: the host name or IP checked. Once on, each new remote host seen by Traffic is checked automatically.
- api.abuseipdb.com: the IPv4 address checked and your own API key, only if you entered one.

Only when you start them
- Ping, traceroute, port test, DNS resolution: the host you type.
- DNS presets: set Windows DNS to Cloudflare, Google or Quad9; your PC then sends all its DNS queries there.

Opened in your browser: github.com, discord.com, and for a host in Traffic: virustotal.com, talosintelligence.com, abuseipdb.com, urlhaus.abuse.ch.

Local only: the dashboard metrics server listens on 127.0.0.1 and needs a key created at each start. WebView2 runs in private mode.

Stored on your PC: the app runs as administrator and keeps its data in C:\ProgramData\Mr-Aurevo-X\Hub-Reseau\Data\<your user SID>\ (its user-settings.json, RoadWay-X\ with the Traffic data and your AbuseIPDB key in plain text, hosts-backups\, hosts-profiles\, exports\), which only administrators can change. It only reads %LOCALAPPDATA%\Mr-Aurevo-X\ (the shared user-settings.json, data of older versions, copied once). Older versions also wrote %LOCALAPPDATA%\PCCommand\ and an empty SiteCheck\ folder. The paths are listed above with a copy button.

To remove everything: undo the system changes you made (DNS, hosts, firewall, proxy), uninstall or delete the app folder, then delete the folders above. Full details: PRIVACY.md.
