<!-- appkit:start -->
<!-- appkit:end -->

## This repository

<!-- Keep under 40 lines. Only what an agent cannot learn from the shared rules. -->
- Crate in `app/`. Entry `app/src/main.rs`; engine in `app/src/engine*`, UI in `app/src/ui*`, Win32 in `app/src/win.rs`.
- Checks: `python ../app-standards/scripts/appkit.py check`.
- Pictures: `python ../app-standards/scripts/appkit.py pictures` (needs a release build).
- App-specific data scripts: `scripts/` (e.g. NetScan `make_oui.py`, PasteHistory `emoji.py`).
- Gotchas: <fill in>
