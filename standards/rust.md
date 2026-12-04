# Rust rules

## Toolchain
- One pinned version for all three apps in `rust-toolchain.toml` (`profile = "minimal"`, components `rustfmt`, `clippy`). Raise it here and sync; never in one app alone.
- `edition = "2024"`, `rust-version` equal to the pinned toolchain's minor.

## Lints (`[lints]` in Cargo.toml, synced from `templates/lints.toml`)
```toml
[lints.rust]
unsafe_op_in_unsafe_fn = "deny"
rust_2018_idioms = { level = "warn", priority = -1 }
unused_qualifications = "warn"

[lints.clippy]
undocumented_unsafe_blocks = "warn"
unwrap_used = "warn"
expect_used = "warn"
dbg_macro = "warn"
todo = "warn"
large_futures = "warn"
needless_pass_by_value = "warn"
```
Tests may `#[allow(clippy::unwrap_used)]` at module level.

## Errors
- Library-style modules return `Result<T, E>` with a small enum per module, or `std::io::Error` where the cause is I/O. No `anyhow` in the apps.
- The UI shows errors in words a user understands and keeps the technical text in the log.
- `panic = "abort"` in release; a crash handler writes a report (shared `crash.rs`).

## Structure
- `app/` holds the crate. `engine/` has no egui imports; `ui/` has no Win32 calls except through `win.rs`.
- Keep `main.rs` to argument parsing and start-up. One file per feature; split when a file passes ~800 lines.
- Threads: one worker per long job, communicating through channels or `parking_lot` locks held briefly. No lock held across a repaint.

## Profiles (synced)
```toml
[profile.dev]
opt-level = 1
debug = "line-tables-only"
[profile.dev.package."*"]
opt-level = 2          # dependencies fast, own code quick to rebuild

[profile.release]
opt-level = 3
lto = "thin"
codegen-units = 1
panic = "abort"
strip = true
```

## Dependencies
- Prefer what another app already uses (eframe/egui 0.38, windows-sys 0.101, serde, parking_lot, ureq 3 with native-tls).
- `default-features = false` and only the features you need. Check with `cargo tree -e features` before adding.
- Dependabot weekly, grouped, for cargo and actions.
