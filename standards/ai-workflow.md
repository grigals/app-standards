# Working with AI without wasting tokens

## Files an agent reads
- `CLAUDE.md` starts with `@AGENTS.md`; other tools read `AGENTS.md` directly, so there is one file to keep right. Private notes may follow in `CLAUDE.md` when it is gitignored; `sync` never overwrites it.
- `AGENTS.md` = the synced shared block (about 60 lines) + `## This repository` (layout, commands, gotchas, under 40 lines).
- Long rules live in `standards/*.md` and are read only when a task touches them.

## Scripts instead of regenerated code
Every job an agent kept re-inventing is one `appkit.py` command with short output:

| Command | Replaces |
| --- | --- |
| `check` | running fmt, two clippy feature sets and tests one by one, reading long logs |
| `notices` | three different licence scripts |
| `package` | hand-written copy and zip steps |
| `install-test` | three PowerShell install tests |
| `probe` | ad-hoc CPU and memory checks |
| `release 1.4.0` | bumping Cargo.toml, lockfile, commit, tag |
| `pictures` (next) | two picture scripts |
| `sync` | copying rules and CI between repos by hand |

## Task habits
- Give the agent the task, the files involved and the check to run. Ask for a plan only for multi-file work.
- One thread per task; start fresh rather than dragging a long session.
- Let CI run the full suite; locally run `appkit.py check` once before pushing.
- When an agent explains the same thing twice, it belongs in `## This repository` or a script.
