# app-standards

This repository holds rules, reusable workflows and scripts for the grigals apps. It has no app code.

- `standards/agents-core.md` is copied verbatim into each app's `AGENTS.md` by `scripts/appkit.py sync`. Its rules are for the apps, not this repository.
- Keep every file short. A rule that needs more than a screen goes in its own file and `agents-core.md` links it.
- Never add personal paths, e-mail addresses, tokens or anything from a user's machine. `self-check.yml` greps for them.
- A change to a workflow input or to `appkit.toml` keys is a breaking change: bump the major tag and say what apps must change.
