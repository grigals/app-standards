# Updates and installs

## Install
- Per-user, no admin: `%LOCALAPPDATA%\Programs\<App>`, Start menu shortcut, uninstall entry under HKCU.
- The app is its own installer: `<App>-Setup-<version>.exe` runs `--install`. `--install --silent` and `--uninstall --silent` work without any window. (SwiftFind moves from its separate `setup` binary to this.)
- Installing over an existing install keeps settings and data. Uninstall asks whether to keep data; silent uninstall keeps it.
- Optional portable zip: a `portable.txt` beside the exe keeps data in that folder.
- CI installs twice, uninstalls, and checks nothing is left (`appkit.py install-test`).

## Updates
- Source is fixed at build time: `APP_REPO=grigals/<app>` from `appkit.toml`. The app refuses any other owner or repo, and only downloads from `https://github.com/<repo>/releases/download/`. A user may point "Updates" at another repo to see its releases, but only the built-in repo is ever installed (NetScan does this today).
- Each release ships `SHA256SUMS.txt`; the app checks the hash before running the new installer.
- Channels: Stable gets full releases; Test also gets pre-releases (tags with a dash, `v1.2.0-beta.1`).
  A pre-release may be tagged on `dev` once CI passed there; full releases come only from `main`.
- Check at most once a day, in the background, never while the user is typing in the app. "Check now" in Settings › Updates.
- The update replaces the exe and restarts only when the user agrees.
