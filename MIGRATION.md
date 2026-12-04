# Moving each app onto app-standards

Order: NetScan first (needs the most), then PasteHistory, then SwiftFind. One PR per app, CI-only changes kept apart from code changes.

## All three
1. Add `appkit.toml` (from `templates/`), run `appkit.py sync`, commit "Adopt app-standards v1.0.0".
2. Delete the per-app licence script (`notices.py`, `licenses.py`, `make_notices.py`); app-specific notice texts move to `app/notices/*.txt`.
3. Add the `[lints]` table from `standards/rust.md`; fix what it reports in a separate commit.
4. Set probe budgets: run `appkit.py probe` three times, take the worst, double it.
5. Rename the CLI flags to the shared contract (`--theme light|dark` replaces `--dark` / `--light`); keep the old ones as hidden aliases for one release.

## NetScan
- Updater: already installs only from grigals/netscan (other sources are shown, never installed; fixed in `0a65539`). Nothing to do.
- `rust-toolchain.toml` moves from `app/` to the repo root; `rustfmt.toml` width 140 goes, one reformat commit.
- CI: stop running on every branch push; the release stops re-running CI and takes the main build.
- Settings already match the shared order; it is the reference.

## PasteHistory
- Release stops calling `build.yml` again on the tag; takes the main build.
- Settings search becomes the shared implementation (it is the model for the others).
- Reorder settings pages: Appearance before Shortcuts, Backup and files before Updates.

## SwiftFind
- Fold the separate `setup` binary into `swiftfind.exe --install`, so all three install the same way.
- CI already matches the shared design; switch to the reusable workflow.
- Add a "Backup and files" settings page.

## Later (phase 2): `grigals-ui` crate in this repository
Theme tokens, settings window with search, title bar, tray menu, updater, installer and crash handler, shared as a git dependency pinned to a tag. Start with the updater and installer: they are the most duplicated and the riskiest to get wrong three times.
