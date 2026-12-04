# Testing

## What to test
- Behaviour a plausible change could break and no other test catches: parsers, search/query logic, storage, settings migration, update source checks.
- Assert relations ("contains", "sorted", "unchanged after reload"), not exact values we chose.
- Integration tests: one binary per crate, `tests/it/main.rs`.
- Hostile input: every parser has a test that feeds it truncated, empty and random bytes and expects an error, not a panic.

## Install test (CI, every build)
Install, install again over it, uninstall; check files, shortcut, uninstall entry and PATH. `appkit.py install-test`.

## Resource test (CI, every build): `appkit.py probe`
The app runs with `--demo` on the runner. `appkit.py probe` samples the process through Win32 (GetProcessTimes, GetProcessMemoryInfo) and fails the job when a budget in `appkit.toml` is broken:

| Measure | Why | Default budget |
| --- | --- | --- |
| Start-up to first frame | slow start | 1500 ms |
| CPU time while idle (30 s, window shown, no input) | busy repaint loops, spinning threads | 300 ms |
| CPU time while hidden in the tray (next) | timers that never sleep | 100 ms |
| Working set after settle | memory hog | per app |
| Private bytes growth, second half of the run | leaks | 10 MB |
| Handle count growth, second half of the run | handle leaks | 50 |

The app settles for 10 s first, then is sampled every 5 s. Growth counts only the second half, so start-up work that levels off passes and a leak that keeps climbing fails. CPU *time* (not %) is used because it is stable on shared runners. Budgets are set at ~2x today's measured value, so a real regression fails and noise does not.

## Benchmarks
`--bench` stays per app and is run by hand before a release. CI does not gate on timings.
