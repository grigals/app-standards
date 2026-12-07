"""appkit: the shared jobs for the grigals apps, so nobody (human or AI) rewrites them per repo.

Run from an app's root folder (the one with appkit.toml):
    python ../app-standards/scripts/appkit.py <command> [--ci]

Commands
    check          fmt, clippy for every feature set, tests. Prints only what failed.
    notices        write THIRD-PARTY-LICENSES.txt for the Windows build
    package        release build, then dist/<App>-Setup-<version>.exe plus extra files
    install-test   install twice, uninstall, check what is left (Windows, changes the per-user install!)
    probe          start-up time, idle CPU time, memory and handle budgets from appkit.toml (Windows)
    release X.Y.Z  set the version, refresh Cargo.lock, commit and tag (does not push)
    sync           copy managed files from app-standards; --verify only checks they match
Output is short on purpose: one line per step, details only on failure.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import tomllib

HERE = pathlib.Path(__file__).resolve().parent
STANDARDS = HERE.parent
ROOT = pathlib.Path.cwd()
APP = ROOT / "app"
TARGET = "x86_64-pc-windows-msvc"

# Files `sync` manages: source in app-standards -> path in the app.
MANAGED = {
    "templates/.github/workflows/ci.yml": ".github/workflows/ci.yml",
    "templates/.github/workflows/release.yml": ".github/workflows/release.yml",
    "templates/dependabot.yml": ".github/dependabot.yml",
    "templates/rust-toolchain.toml": "rust-toolchain.toml",
    "templates/clippy.toml": "app/clippy.toml",
    "templates/rustfmt.toml": "app/rustfmt.toml",
}
BLOCK = re.compile(r"<!-- appkit:start[^>]*-->.*?<!-- appkit:end -->", re.S)


def config() -> dict:
    path = ROOT / "appkit.toml"
    if not path.exists():
        sys.exit("appkit: no appkit.toml here. Run from the app's root folder.")
    return tomllib.loads(path.read_text("utf-8"))


def run(cmd: list[str], *, cwd=APP, env=None, quiet=True) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, cwd=cwd, env={**os.environ, **(env or {})}, capture_output=quiet, text=True,
                       encoding="utf-8", errors="replace")
    return p


def step(name: str, cmd: list[str], **kw) -> bool:
    t = time.monotonic()
    p = run(cmd, **kw)
    took = f"{time.monotonic() - t:.0f}s"
    if p.returncode == 0:
        print(f"ok    {name} ({took})")
        return True
    print(f"FAIL  {name} ({took})")
    text = (p.stdout or "") + (p.stderr or "")
    # Keep the useful part: compiler errors and failing tests, not the progress noise.
    keep = [l for l in text.splitlines() if not l.lstrip().startswith(("Compiling", "Checking", "Downloaded",
                                                                      "Downloading", "Running", "Finished"))]
    print("\n".join(keep[-80:]))
    return False


def version() -> str:
    m = re.search(r'^version\s*=\s*"([^"]+)"', (APP / "Cargo.toml").read_text("utf-8"), re.M)
    return m.group(1) if m else sys.exit("appkit: no version in app/Cargo.toml")


# ---------------------------------------------------------------- check
def cmd_check(a) -> int:
    cfg = config()
    ok = step("fmt", ["cargo", "fmt", "--check"])
    for fs in cfg.get("check", {}).get("feature_sets", [""]):
        extra = fs.split()
        ok &= step(f"clippy {fs}".strip(), ["cargo", "clippy", "--locked", "--all-targets", *extra, "--", "-D", "warnings"])
    ok &= step("test", ["cargo", "test", "--locked", "--quiet"])
    return 0 if ok else 1


# ---------------------------------------------------------------- notices
LICENCE_NAMES = ("license", "licence", "copying", "notice", "unlicense", "ofl", "ufl")


def write_notices(out: pathlib.Path, app_name: str) -> None:
    tree = run(["cargo", "tree", "--locked", "-e", "normal", "--target", TARGET, "--prefix", "none", "-f", "{p}"]).stdout
    used = {tuple(l.split()[:2]) for l in tree.splitlines() if l.strip()}
    meta = json.loads(run(["cargo", "metadata", "--locked", "--format-version", "1", "--filter-platform", TARGET]).stdout)
    lines = [f"Third-party software in {app_name}", "",
             f"{app_name} is built with the packages below. Each stays under its own licence.", ""]
    texts: dict[str, list[str]] = {}
    missing = []
    for p in sorted(meta["packages"], key=lambda p: (p["name"], p["version"])):
        if p["source"] is None or (p["name"], "v" + p["version"]) not in used:
            continue
        name = f"{p['name']} {p['version']}"
        lines.append(f"{name}  ({p['license'] or 'see text'})  {p['repository'] or ''}".rstrip())
        folder = pathlib.Path(p["manifest_path"]).parent
        files = sorted(f for f in folder.rglob("*") if f.is_file() and f.suffix.lower() in ("", ".md", ".txt")
                       and f.name.lower().startswith(LICENCE_NAMES))
        for f in files:
            texts.setdefault(f.read_text("utf-8", "replace").replace("\r\n", "\n").strip(), []).append(name)
        if not files:
            missing.append(p)
    # App-specific extras (fonts, data sets) go in app/notices/*.txt, first line = title.
    for extra in sorted((APP / "notices").glob("*.txt")):
        body = extra.read_text("utf-8").strip()
        title, _, text = body.partition("\n")
        lines.append(title)
        texts.setdefault(text.strip(), []).append(title)
    if missing:
        # egui and friends ship without a licence file; their authors offer them under the licence named.
        lines += ["", "=" * 78, "Published without a licence file; these authors offer them under the licence named above.", ""]
        for p in missing:
            who = ", ".join(re.sub(r" *<[^>]*>", "", a) for a in p["authors"]) or p["name"] + " contributors"
            lines.append(f"{p['name']} {p['version']}: {p['license']}. Copyright (c) {who}")
        mit = (ROOT / "LICENSE").read_text("utf-8").split("\n\n", 2)
        if len(mit) == 3 and "MIT License" in mit[0]:
            lines += ["", "Text of the MIT licence:", "", mit[2].strip()]
    lines += ["", f"{app_name} also contains parts of the Rust standard library (MIT OR Apache-2.0, The Rust Project Developers)."]
    for text, names in texts.items():
        lines += ["", "=" * 78, "Used by: " + ", ".join(dict.fromkeys(names)), "-" * 78, "", text]
    out.write_text("\n".join(lines) + "\n", "utf-8", newline="\n")
    print(f"ok    notices: {len(texts)} licence texts -> {out.name}" + (f"; {len(missing)} without a file, credited by author" if missing else ""))


def cmd_notices(a) -> int:
    write_notices(ROOT / "THIRD-PARTY-LICENSES.txt", config()["app"]["name"])
    return 0


# ---------------------------------------------------------------- package
def cmd_package(a) -> int:
    cfg = config()
    app, pkg = cfg["app"], cfg.get("package", {})
    env = {"APP_REPO": app["repo"]}
    if pkg.get("rustflags"):
        env["RUSTFLAGS"] = pkg["rustflags"]
    if not step("build --release", ["cargo", "build", "--release", "--locked"], env=env):
        return 1
    dist = ROOT / "dist"
    shutil.rmtree(dist, ignore_errors=True)
    dist.mkdir()
    write_notices(ROOT / "THIRD-PARTY-LICENSES.txt", app["name"])
    v = version()
    setup = dist / f"{app['name']}-Setup-{v}.exe"
    shutil.copy2(APP / "target" / "release" / app["exe"], setup)
    for f in pkg.get("extra_files", []):
        shutil.copy2(ROOT / f, dist / pathlib.Path(f).name)
    if pkg.get("portable_zip"):
        port = ROOT / "portable"
        shutil.rmtree(port, ignore_errors=True)
        port.mkdir()
        shutil.copy2(setup, port / app["installed_exe"])
        for f in pkg.get("extra_files", []):
            shutil.copy2(ROOT / f, port)
        (port / "portable.txt").write_text("Keeps the settings and data in this folder.\n", "utf-8")
        shutil.make_archive(str(dist / f"{app['name']}-Portable-{v}"), "zip", port)
        shutil.rmtree(port)
    print(f"ok    package: {', '.join(p.name for p in dist.iterdir())}")
    return 0


# ---------------------------------------------------------------- install-test
def cmd_install_test(a) -> int:
    if os.name != "nt":
        sys.exit("appkit: install-test runs on Windows only")
    if not a.ci and input("This replaces your installed copy of the app. Type yes: ").strip() != "yes":
        return 1
    import winreg

    app = config()["app"]
    name = app["name"]
    setup = next((ROOT / "dist").glob(f"{name}-Setup-*.exe"), None) or sys.exit("appkit: run package first")
    folder = pathlib.Path(os.environ["LOCALAPPDATA"]) / "Programs" / name
    link = pathlib.Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs" / f"{name}.lnk"
    key = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{name}"

    def entry():
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
                return winreg.QueryValueEx(k, "DisplayVersion")[0]
        except OSError:
            return None

    problems = []
    for round_ in ("install", "install again"):
        p = subprocess.run([str(setup), "--install", "--silent"], timeout=120)
        if p.returncode:
            problems.append(f"{round_} exited {p.returncode}")
        for f in config().get("install", {}).get("expect", [app["installed_exe"]]):
            if not (folder / f).exists():
                problems.append(f"{round_}: {f} missing")
        if not link.exists():
            problems.append(f"{round_}: no Start menu shortcut")
        if entry() != version():
            problems.append(f"{round_}: uninstall entry shows {entry()}, expected {version()}")
    subprocess.run([str(folder / app["installed_exe"]), "--uninstall", "--silent"], timeout=120)
    for _ in range(30):
        if not folder.exists():
            break
        time.sleep(1)
    for what, left in (("folder", folder.exists()), ("shortcut", link.exists()), ("uninstall entry", entry() is not None)):
        if left:
            problems.append(f"uninstall left the {what}")
    if problems:
        print("FAIL  install-test\n  " + "\n  ".join(problems))
        return 1
    print("ok    install-test: installed, reinstalled, uninstalled cleanly")
    return 0


# ---------------------------------------------------------------- probe
def cmd_probe(a) -> int:
    if os.name != "nt":
        sys.exit("appkit: probe runs on Windows only")
    import ctypes
    from ctypes import wintypes as w

    cfg = config()
    app, b = cfg["app"], cfg.get("probe", {})
    exe = APP / "target" / "release" / app["exe"]
    k32, u32, psapi = ctypes.windll.kernel32, ctypes.windll.user32, ctypes.windll.psapi

    class PMC(ctypes.Structure):
        _fields_ = [("cb", w.DWORD), ("PageFaultCount", w.DWORD)] + [(n, ctypes.c_size_t) for n in (
            "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
            "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage",
            "PrivateUsage")]

    env = dict(os.environ)
    gl = os.environ.get("APPKIT_GL_DIR")
    if gl:
        # CI runners have no OpenGL 2+ driver, so eframe/glow cannot start. Run a copy of the exe
        # beside Mesa's software OpenGL (opengl32.dll from mesa-dist-win), never in target/.
        run_dir = ROOT / "probe-run"
        shutil.rmtree(run_dir, ignore_errors=True)
        run_dir.mkdir()
        shutil.copy2(exe, run_dir / exe.name)
        for dll in pathlib.Path(gl).glob("*.dll"):
            shutil.copy2(dll, run_dir / dll.name)
        exe = run_dir / exe.name
        env["GALLIUM_DRIVER"] = "llvmpipe"
    log = ROOT / "probe-output.txt"
    out = log.open("w", encoding="utf-8")
    proc = subprocess.Popen([str(exe), *b.get("args", ["--demo"])], stdout=out, stderr=subprocess.STDOUT, env=env)
    h = k32.OpenProcess(0x1000 | 0x0400 | 0x0010, False, proc.pid)  # query limited, query, vm read

    def sample():
        c, e, kt, ut = (w.FILETIME() for _ in range(4))
        k32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(kt), ctypes.byref(ut))
        cpu = sum((t.dwHighDateTime << 32 | t.dwLowDateTime) for t in (kt, ut)) / 10_000  # ms
        m = PMC(); m.cb = ctypes.sizeof(PMC)
        psapi.GetProcessMemoryInfo(h, ctypes.byref(m), m.cb)
        handles = w.DWORD(); k32.GetProcessHandleCount(h, ctypes.byref(handles))
        return {"cpu_ms": cpu, "ws_mb": m.WorkingSetSize / 2**20, "private_mb": m.PrivateUsage / 2**20,
                "handles": handles.value}

    def has_window() -> bool:
        found = []
        cb = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

        def each(hwnd, _):
            pid = w.DWORD(); u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == proc.pid and u32.IsWindowVisible(hwnd):
                found.append(hwnd)
            return True
        u32.EnumWindows(cb(each), 0)
        return bool(found)

    t0 = time.monotonic()
    while not has_window() and time.monotonic() - t0 < 20 and proc.poll() is None:
        time.sleep(0.02)
    startup_ms = (time.monotonic() - t0) * 1000

    def fail(why: str) -> int:
        if proc.poll() is None:
            proc.kill()
        out.close()
        tail = log.read_text("utf-8", "replace").strip().splitlines()[-20:]
        print(f"FAIL  probe: {why}" + ("".join("\n  " + l for l in tail) if tail else ""))
        return 1

    # A process that is gone measures as zero everywhere, which would pass every budget.
    if proc.poll() is not None:
        return fail(f"the app exited with code {proc.returncode} before showing a window")
    if not has_window():
        return fail("no visible window within 20 s")
    time.sleep(b.get("settle_seconds", 10))  # first frames, fonts, caches, tray, background threads
    # Sample every 5 s. Growth is judged over the second half only: start-up work that is still
    # finishing levels off there, while a real leak keeps climbing.
    samples = [sample()]
    idle = b.get("idle_seconds", 30)
    for _ in range(max(2, idle // 5)):
        time.sleep(5)
        if proc.poll() is not None:
            return fail(f"the app exited with code {proc.returncode} while idle")
        samples.append(sample())
    first, mid, last = samples[0], samples[len(samples) // 2], samples[-1]
    proc.terminate()
    out.close()
    report = {
        "startup_ms": round(startup_ms),
        "idle_cpu_ms": round(last["cpu_ms"] - first["cpu_ms"]),
        "working_set_mb": round(last["ws_mb"], 1),
        "private_growth_mb": round(last["private_mb"] - mid["private_mb"], 1),
        "handle_growth": last["handles"] - mid["handles"],
    }
    series = {"handles": [s["handles"] for s in samples], "private_mb": [round(s["private_mb"], 1) for s in samples]}
    (ROOT / "probe-report.json").write_text(json.dumps({**report, "every_5s": series}, indent=2), "utf-8")
    bad = [f"{k} {v} > {b[k]}" for k, v in report.items() if k in b and v > b[k]]
    line = ", ".join(f"{k} {v}" for k, v in report.items()) + f"\n  handles every 5 s: {series['handles']}"
    if bad or first["ws_mb"] <= 0:
        print(f"FAIL  probe: {'; '.join(bad) or 'could not read the process'}\n  {line}")
        return 1
    print(f"ok    probe: {line}")
    return 0


# ---------------------------------------------------------------- release
def cmd_release(a) -> int:
    v = a.version.lstrip("v")
    if not re.fullmatch(r"\d+\.\d+\.\d+(-[0-9A-Za-z.]+)?", v):
        sys.exit("appkit: version must look like 1.4.0 or 1.4.0-beta.1")
    if run(["git", "status", "--porcelain"], cwd=ROOT).stdout.strip():
        sys.exit("appkit: commit or stash your changes first")
    cargo = APP / "Cargo.toml"
    text = cargo.read_text("utf-8")
    cargo.write_text(re.sub(r'^version\s*=\s*"[^"]+"', f'version = "{v}"', text, count=1, flags=re.M), "utf-8")
    if not step("refresh Cargo.lock", ["cargo", "update", "--workspace", "--offline"]):
        return 1
    run(["git", "commit", "-qam", f"Release v{v}"], cwd=ROOT)
    run(["git", "tag", f"v{v}"], cwd=ROOT)
    branch = run(["git", "branch", "--show-current"], cwd=ROOT).stdout.strip() or "main"
    if "-" not in v and branch != "main":
        print(f"note  only test versions (with a dash) are released from {branch}; this one needs main")
    print(f"ok    committed and tagged v{v}. Push when CI on {branch} is green:\n      git push origin {branch} v{v}")
    return 0


# ---------------------------------------------------------------- sync
def rendered(src: pathlib.Path, cfg: dict) -> str:
    text = src.read_text("utf-8")
    return text.replace("{{STANDARDS_REF}}", cfg["standards"]).replace("{{APP_NAME}}", cfg["app"]["name"])


def agents_block(std: pathlib.Path) -> str:
    body = (std / "standards/agents-core.md").read_text("utf-8").strip()
    digest = hashlib.sha256(body.encode()).hexdigest()[:16]
    return f"<!-- appkit:start sha256={digest} -->\n{body}\n<!-- appkit:end -->"


def cmd_sync(a) -> int:
    cfg = config()
    std = pathlib.Path(a.standards).resolve() if a.standards else STANDARDS
    if not a.verify:
        tag = run(["git", "describe", "--tags", "--exact-match"], cwd=std).stdout.strip()
        if tag != cfg["standards"]:
            print(f"note  app-standards checkout is at '{tag or 'no tag'}', appkit.toml wants {cfg['standards']}")
    drift = []
    for src, dst in MANAGED.items():
        want, path = rendered(std / src, cfg), ROOT / dst
        if not path.exists() or path.read_text("utf-8") != want:
            drift.append(dst)
            if not a.verify:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(want, "utf-8", newline="\n")
    # CLAUDE.md may hold private notes (NetScan gitignores it), so it is never overwritten or checked:
    # created when missing, and a note is printed when it does not point at AGENTS.md.
    claude = ROOT / "CLAUDE.md"
    if not a.verify:
        if not claude.exists():
            claude.write_text("@AGENTS.md\n", "utf-8", newline="\n")
        elif "@AGENTS.md" not in claude.read_text("utf-8", "replace"):
            print("note  CLAUDE.md does not import AGENTS.md; add the line @AGENTS.md at its top")
    agents = ROOT / "AGENTS.md"
    current = agents.read_text("utf-8") if agents.exists() else (std / "templates/AGENTS.md").read_text("utf-8")
    block = agents_block(std)
    new = BLOCK.sub(lambda _: block, current) if BLOCK.search(current) else block + "\n\n" + current
    if new != (agents.read_text("utf-8") if agents.exists() else ""):
        drift.append("AGENTS.md")
        if not a.verify:
            agents.write_text(new, "utf-8", newline="\n")
    if a.verify and drift:
        print("FAIL  sync --verify: these differ from app-standards " + cfg["standards"] + ": " + ", ".join(drift))
        print("      run: python ../app-standards/scripts/appkit.py sync, and commit")
        return 1
    print(f"ok    sync: {'updated ' + ', '.join(drift) if drift and not a.verify else 'all managed files match'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="appkit", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("check", "notices", "package", "install-test", "probe"):
        sub.add_parser(name).add_argument("--ci", action="store_true", help="non-interactive, for CI")
    r = sub.add_parser("release"); r.add_argument("version")
    s = sub.add_parser("sync")
    s.add_argument("--verify", action="store_true", help="only check, change nothing")
    s.add_argument("--standards", help="path to an app-standards checkout (default: this script's repo)")
    s.add_argument("--ci", action="store_true")
    a = ap.parse_args()
    return {"check": cmd_check, "notices": cmd_notices, "package": cmd_package, "install-test": cmd_install_test,
            "probe": cmd_probe, "release": cmd_release, "sync": cmd_sync}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
