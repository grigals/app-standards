# app-standards

One source of truth for the grigals Windows apps: [SwiftFind](https://github.com/grigals/swiftfind), [PasteHistory](https://github.com/grigals/paste-history) and [NetScan](https://github.com/grigals/netscan).

Change a rule, a workflow or a script **here, once**. Each app pins a tag of this repository and picks the change up with one command.

| Folder | What it holds |
| --- | --- |
| `standards/` | The rules, as short Markdown files. `agents-core.md` is the part copied into every app's `AGENTS.md`. |
| `.github/workflows/` | Reusable workflows: `app-ci.yml` (check, build, install test, resource test) and `app-release.yml` (publish what CI built). |
| `scripts/` | `appkit.py`, the one script for the jobs that used to be rewritten in every repo, including the CPU and memory probe. |
| `MIGRATION.md` | What each app changes to adopt this, in order. |
| `templates/` | The thin files each app keeps: `ci.yml`, `release.yml`, `AGENTS.md`, `CLAUDE.md`, `appkit.toml`, toolchain and lint configs, README skeleton. |

## Using it in an app

1. Copy `templates/` into the app once and fill in `appkit.toml`.
2. Keep this repository checked out next to the apps (for example `..\app-standards`).
3. From the app folder:

```
python ..\app-standards\scripts\appkit.py sync
```

`sync` copies the managed files at the tag named in `appkit.toml`, and CI fails when a copy drifts, so every app always says which version of the rules it follows.

## Changing a rule

Edit the file here, tag a new version (`v1.3.0`), then run `appkit.py sync` in each app and commit. A rule change and a code change are separate commits.

## Licence

MIT. Nothing here is secret: it is the same CI, scripts and rules the public apps already show.
