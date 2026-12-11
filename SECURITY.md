# Security policy — PC Command | Network

## Supported versions

Only the latest release on <https://github.com/Mr-Aurevo-X/Hub-Reseau/releases/latest> receives
security fixes. Please check that a problem still exists there before reporting it.

## Reporting a vulnerability

Please report security problems **privately**, never in a public issue, pull request or Discord
message:

1. Open <https://github.com/Mr-Aurevo-X/Hub-Reseau/security/advisories/new>
   (repository → **Security** tab → **Report a vulnerability**).
2. Describe the problem, the app version, your Windows version and the steps to reproduce.
   A proof of concept helps, but please do not include other people's data.

What to expect: this is a free project maintained by one person in their spare time. You will
get an answer as soon as possible, usually within a few days. Fixes ship as a new release,
credited to you in the release notes if you wish. There is no bug bounty.

## Scope

The app runs elevated (UAC) and changes network settings, so these matter most:

- a value from outside (process name, host name, DNS entry, firewall rule name, Wi-Fi profile,
  web page) reaching a command line or PowerShell script as code;
- a web page, another machine or a non-elevated process reading data from, or driving, the
  local metrics server on `127.0.0.1` or the app's window;
- a system change made without the confirmation step;
- network traffic other than what [`PRIVACY.md`](PRIVACY.md) describes.

Out of scope: problems that need an attacker who already runs code as administrator, the
intended admin features themselves (they change what you ask them to change), modified builds
from other sources, and the SmartScreen warning on unsigned builds.

## Design notes

- Values are passed to PowerShell through environment variables, never pasted into scripts
  (`backend/ps_args.py`).
- System-changing actions need a short-lived confirmation token issued by the backend
  (`ConfirmGate` in `backend/security.py`), not only a dialog in the page.
- The metrics server listens on `127.0.0.1` only, needs a per-session key and refuses other
  `Host` names.
- Links opened in the browser are allowlisted in `backend/hub_update.py`.
