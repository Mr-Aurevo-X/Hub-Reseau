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
- Serious actions (listed in `backend/grave_actions.py`) also need a Yes in a Windows message box
  opened by the Hub itself: the page can neither answer it nor choose its text.
- The metrics server listens on `127.0.0.1` only, needs a per-session key, refuses other
  `Host` names and binds its port exclusively, so no other program can listen on it too.
- Links opened in the browser are allowlisted in `backend/hub_update.py`.
- The page can call only the methods listed in `tests/test_js_api_surface.py`. The bridge refuses
  any other name, private attributes included (`backend/js_api_guard.py`).
- The installer puts the whole app (exe, interface, Python runtime and DLLs) in
  `C:\Program Files\Hub-Reseau\`, which programs without administrator rights cannot change.
  Nothing is unpacked to `%TEMP%`. The elevated app ignores the `WEBVIEW2_*` environment
  variables, which any program of the session can set; the WebView2 folder, the browser
  arguments and private mode go through the WebView2 API (`backend/webview2_setup.py`).
- WebView2 runs its own processes without administrator rights, so its profile cannot live in
  Program Files. The elevated app keeps it in
  `%ProgramData%\Mr-Aurevo-X\Hub-Reseau\WebView2\<user SID>` (`backend/admin_folders.py`):
  ProgramData comes from the Windows API, each folder is created with its rights already set
  (SYSTEM and administrators full control, users read), a link or a folder owned by anyone else
  is refused, a folder the user created first is set aside (`<name>.old-…`) and made anew, and only
  the last folder lets the user write inside it. The elevated app never writes or deletes in
  that folder itself. Never `%TEMP%`.
- The elevated app never creates, writes, replaces or deletes anything in a folder that
  programs without administrator rights can change (`%LOCALAPPDATA%`, `%APPDATA%`, `%TEMP%`):
  a junction there would turn that into an administrator write elsewhere. Its own files go to
  `%ProgramData%\Mr-Aurevo-X\Hub-Reseau\Data\<user SID>`, created like the WebView2 folder
  (the user can only read it), through an exclusive temp file and a replace. Files of the user
  (the shared `user-settings.json`, a GeoLite2 database, data an older version left in
  `%LOCALAPPDATA%`) are only read, without following a link, junction or hard link, with a
  size limit, and checked; the old data is copied once and never changed. Exports go to the
  protected folder, and the "start with Windows" shortcut is refused when elevated.
  `tests/test_elevated_writes.py` lists every write left in the code.
- A portable copy (built from source, or the zip of v2.0.6 and earlier) runs as administrator
  from a folder you can change without administrator rights: a program already running in your
  session could alter it. Use the installer. Reports that only apply to a portable copy are out
  of scope.
