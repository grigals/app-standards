# CI: build once, release what was tested

## Compiles from change to release
| Step | Runs | Compiles |
| --- | --- | --- |
| Push to a branch without a PR | nothing | 0 |
| Pull request (each push) | `app-ci.yml` | check job + build job, side by side |
| Merge or push to `main` | `app-ci.yml` | same, saves the cache |
| Tag `vX.Y.Z` | `app-release.yml` | **0**: downloads the installer CI built on `main` for that commit |

Working alone, push small changes straight to `main`: one run, then tag. Use PRs for AI sessions or risky work.

## Rules
- `paths-ignore` for `**.md`, `docs/**`, `LICENSE`: docs never compile.
- `concurrency` cancels an older run on the same PR.
- `Swatinem/rust-cache`, one key per job, **saved only on `main`** so branches cannot poison it.
- Check job uses `opt-level = 1`, no debug info: tests compile fast. Build job is the real release profile and its exe is the one that ships.
- Actions pinned by SHA with the version in a comment; Dependabot bumps them.
- The release fails if the tag does not match `app/Cargo.toml` or if CI on `main` has not passed for that commit.
- Every app calls the same reusable workflow at a tag (`@v1`). A CI fix is one commit here, one tag, one `sync` per app.

## Targets
Warm cache: check ~3 min, build ~4 min, side by side. Cold (new toolchain or lockfile change): ~10 min.

## Not worth it (measured or judged)
- Matrix builds, Linux/macOS legs, nightly jobs, coverage services: the apps are Windows-only.
- sccache: rust-cache already covers dependencies; the own crate rebuilds anyway.
- Running CI again on the tag: the release reuses the `main` build instead.
