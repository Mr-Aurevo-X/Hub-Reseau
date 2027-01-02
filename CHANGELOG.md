# Changelog — PC Command | Network

## 2.1.9

- NetAdmin: the "Reset IP / TCP" button is now called "Renew IP address". It releases and renews the IP address and
  resets nothing; its confirmation now says the connection drops for a few seconds.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 2.1.8

- About shows the current name, "PC Command | Network", and the project's new address, github.com/MrAurevo/Hub-Reseau.
- About: the Copy, legal text and Close buttons have their normal look again.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 2.1.7

- Security: serious actions now also ask for a Yes in a Windows message box: stopping a program, blocking an address, changing the hosts file, the DNS servers or a firewall rule, showing a Wi-Fi key.
- Security: the app, which runs as administrator, is better separated from the other programs of your session, and its window runs only the app's own scripts.
- Security: live figures can be read only by the app.
- Traffic: trusting a program now applies to that exact program file. You may have to trust some programs again.
- Traffic: programs in the Windows and Program Files folders are no longer reported as outside the usual folders.
- The title bar shows the app name and version.
- The author's name is now shown as Mr-Aurevo.
- Updates: release pages are also accepted from the project's new GitHub home, MrAurevo. Install this version so that the
  button of an update notice keeps opening the release page after the move; earlier versions refuse the new address.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 2.1.6

- New app icon.
- WifiKey: the list now shows the security and connection mode of each network.
- Traffic: readable rates with units; quiz questions say what they are about, and the result message stays visible.
- Window buttons follow the language.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 2.1.5

- Traffic alerts: when a muted rule, the pop-up setting or the clearing of the history cannot be saved, the Hub now
  says so. It used to show a success message.
- About, "check for updates" box: when the choice cannot be saved, the box goes back to its previous state and a
  message says so. It used to look saved, then came back at the next start.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 2.1.4

Security patch release.

- Security: CSV exports can no longer be read as spreadsheet formulas. A cell taken from a process name, path or host that starts with `=`, `+`, `-` or `@` is now prefixed with a quote.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 2.1.3

- About: the app version is shown again (it read "Version ?" when the dashboard took a few seconds to load).

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 2.1.2

Security patch release.

- Security: upload and download speeds in the traffic flow table are escaped before display.
- Crypto tips: the dialog now works the same way in every app; the Discord and tips buttons no longer open twice per click; XRP and XLM are shown with no destination tag or memo.
- Build: every Python dependency of the app is now pinned to an exact version.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 2.1.1

- Security: the app run as administrator refuses whole drives, `C:\Users` and `ProgramData` as targets, and never opens a shortcut or script file (`.lnk`, `.url`, `.hta`, `.reg`…).
- Window: it finds its own window instead of the one in front, gets its normal size back after minimise or maximise, and can no longer be resized by its edges while maximised; the resize edges no longer get in the way of the window buttons, and dialogs are centred.
- Installer: the app starts after setup with your normal user rights.
- Installer: a copy installed elsewhere by an older version is reported and its desktop shortcut removed; it is no longer uninstalled by the setup.
- French: the proxy section title is shown in full again (it was overwritten by the confirmation text).
- The exe file properties now always show the right version.
- Legal: the in-app terms now say they are governed by Belgian law, like `TERMS.md`; About states the GPL, the source link and the absence of warranty.

Windows builds are not code-signed; SmartScreen may warn. Each asset is listed with its SHA-256 in `SHA256SUMS.txt`.

## 2.1.0 and earlier

See the GitHub releases.
