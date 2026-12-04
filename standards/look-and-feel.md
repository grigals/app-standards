# Look and feel

The three apps should look like one family: same window chrome, same settings layout, same words.

## Theme tokens
Every colour, radius and spacing comes from one table (the future `grigals-ui` crate; until then a synced `theme.rs`).

| Token | Light | Dark | Use |
| --- | --- | --- | --- |
| `bg` | #F7F7F8 | #1E1F22 | window |
| `panel` | #FFFFFF | #26272B | cards, sidebar |
| `text` | #1B1B1F | #E8E8EA | body text |
| `muted` | #5F6068 | #A0A1A8 | secondary text (4.5:1 on `bg`) |
| `accent` | #2F6FEB | #5B8CFF | selection, primary button |
| `danger` | #C62828 | #FF6B6B | destructive |
| `radius` | 6 px | | buttons, inputs, cards |
| `gap` | 8 px | | between controls; 16 px between groups |

Font: egui default (Ubuntu-Light replaced by Segoe UI through `fonts.rs` where available), body 14 px, headings 18 px.
Theme setting: System, Light, Dark. Default System.

## Icons
- One master SVG per app in `assets/icon.svg`, 24 px grid, rounded square background in the app's colour, white glyph.
- `appkit.py icons` (next) will render `icon.ico` (16, 20, 24, 32, 40, 48, 64, 256) and the tray variants. Never hand-export PNGs.
- App colours: SwiftFind blue, PasteHistory violet, NetScan teal. Same shape and corner radius for all three.

## Settings
Same window, same order, same labels in every app. This is the order NetScan already documents and tests; the other two move to it.

1. General (start with Windows, start hidden, tray)
2. Appearance (theme, scale, compact, glass)
3. The app's own pages (NetScan: Scanning, Notifications, Watch list, Commands)
4. Shortcuts (every hotkey, editable)
5. Backup and files (where data lives, export, import, start over)
6. Updates (check automatically, Stable / Test channel, "Check now")
7. About (version, licence, third-party licences, links)

- A unit test in each app asserts the shared names and their order (NetScan's `settings.rs` test is the model).
- Opens with **Ctrl+,** in every app, plus the tray menu entry "Settings".
- A search box at the top of the sidebar. Entries are collected automatically from the controls (PasteHistory's approach), so a new setting is searchable without extra code.
- Changes apply at once; no OK/Cancel. "Reset to defaults" at the bottom of each page.

Gaps today: SwiftFind has no "Backup and files" page; PasteHistory puts Shortcuts before Appearance and Updates before Backup and files.

## Window and tray
- Custom title bar with the same height and buttons in all apps. Mica/Acrylic where Windows 11 offers it.
- Tray menu order: Open, Settings, Check for updates, separator, Quit.

## CLI contract (for screenshots, tests and installers)
`--screenshot FILE`, `--theme light|dark`, `--demo` (invented data only), `--page NAME`, `--dialog NAME`, `--scale N`, `--install`, `--uninstall`, `--silent`, `--bench`.
