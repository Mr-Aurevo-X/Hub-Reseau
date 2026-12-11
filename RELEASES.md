# Releases

Official builds of **PC Command | Network** ship only through this repository's GitHub Releases:

**https://github.com/Mr-Aurevo-X/Hub-Reseau/releases**

Each release provides:

- `Hub-Reseau-Setup-<version>.exe`: Windows installer (admin, Start menu shortcut, uninstaller).
- `Launch-Hub-Reseau.zip`: portable build (extract and run `Launch-Hub-Reseau.exe`).

## Stable

Production tags on the default branch, marked "Latest" on GitHub. Use this unless you are testing.

## Beta

Prerelease tags named `*-beta.*` (GitHub prerelease flag). Expect breakage.

## Isolation

Python dependencies are pinned in `requirements.txt`. See `ISOLATION.md` to run the build in an isolated Windows environment.
