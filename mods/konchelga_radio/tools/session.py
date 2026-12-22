"""Session lifecycle for Konchelga Radio runs: check, prepare, finish, tests.

Keeps the owner's VODKA folder and the RPF layer consistent between runs:
  check   - show installed mod, loader state, diagnostics state and layer SHA;
  prepare - (game closed) install a staging mod, enable loader + diagnostics,
            back up active binaries and move old logs aside, write session.json;
  finish  - (game closed) disable diagnostics, collect logs, verify layer SHA;
  tests   - run every test_*.py in this folder.

Only stdlib, Python 3.10+. Never writes into the game folder.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parents[1]
WORK = ROOT / "work"
DEFAULT_GAME = ROOT.parent / "jeff_alpha_project"
DEFAULT_VODKA = ROOT.parent / "VODKA"
DEFAULT_VICERPF = WORK / "vicerpf-src" / "target" / "release" / "vicerpf.exe"
LOADER = "vicerpf_mods.dll"
PROBE = "konchelga_probe.dll"
HOOKS = ("konchelga_runtime_hooks.asi", "konchelga_c208_hook.asi")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def now() -> str:
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def next_session_id(work: Path) -> int:
    ids = [int(m.group(1)) for p in work.glob("session[0-9]*") if (m := re.fullmatch(r"session(\d+)", p.name))]
    return max(ids, default=0) + 1


def layout(vodka: Path) -> dict[str, Path]:
    return {
        "mods": vodka / "mods",
        "plugins": vodka / "plugins",
        "disabled": vodka / "plugins" / ".disabled",
        "logs": vodka / "logs",
        "archive": vodka / "mods" / "rpf" / "audio.rpf",
        "loader": vodka / "mods" / LOADER,
        "loader_disabled": vodka / "mods" / (LOADER + ".disabled"),
        "probe": vodka / "mods" / PROBE,
        "probe_disabled": vodka / "mods" / (PROBE + ".disabled"),
        "probe_log": vodka / "logs" / "konchelga-probe.log",
        "hooks_log": vodka / "konchelga_runtime_hooks.log",
        "c208_log": vodka / "konchelga_c208_hook.log",
        "vise_proxy": vodka / "xinput1_4.dll",
        "vise_proxy_off": vodka / "xinput1_4.dll.off",
        "vise_log": vodka / "vise.log",
        "loader_log": vodka / "mods" / "vicerpf_mods.log",
        "launcher_log": vodka / "logs" / "launcher.log",
    }


def log_paths(vodka: Path) -> dict[str, Path]:
    p = layout(vodka)
    return {
        "probe.log": p["probe_log"],
        "hooks.log": p["hooks_log"],
        "c208.log": p["c208_log"],
        "vise.log": p["vise_log"],
        "vicerpf_mods.log": p["loader_log"],
        "launcher.log": p["launcher_log"],
    }


def state(vodka: Path) -> dict:
    p = layout(vodka)
    return {
        "loader_active": p["loader"].is_file(),
        "loader_disabled": p["loader_disabled"].is_file(),
        "probe_active": p["probe"].is_file(),
        "probe_disabled": p["probe_disabled"].is_file(),
        "hooks_active": [n for n in HOOKS if (p["plugins"] / n).is_file()],
        "hooks_disabled": [n for n in HOOKS if (p["disabled"] / n).is_file()],
        "vise_active": p["vise_proxy"].is_file(),
        "vise_off": p["vise_proxy_off"].is_file(),
        "vise_sha256": sha256(p["vise_proxy"]) if p["vise_proxy"].is_file() else None,
        "archive": p["archive"].is_file(),
        "archive_sha256": sha256(p["archive"]) if p["archive"].is_file() else None,
    }


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, text=True, encoding="utf-8", errors="replace",
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def vicerpf(vicerpf_exe: Path, *args: str) -> subprocess.CompletedProcess:
    return run([str(vicerpf_exe), *args])


def mod_list(vicerpf_exe: Path, vodka: Path) -> str:
    r = vicerpf(vicerpf_exe, "mod", "list", "--mods", str(vodka / "mods"), "--layer", "vodka")
    return r.stdout.strip()


def mod_version(vicerpf_exe: Path, vodka: Path) -> str | None:
    out = mod_list(vicerpf_exe, vodka)
    for line in out.splitlines():
        if "Konchelga" in line:
            m = re.search(r"(\d+\.\d+\.\d+)", line)
            if m:
                return m.group(1)
    return None


def backup_active(vodka: Path, dest: Path) -> list[dict]:
    """Copy active and disabled loader/diagnostic binaries into dest; returns a manifest."""
    p = layout(vodka)
    dest.mkdir(parents=True, exist_ok=True)
    items = [p["loader"], p["loader_disabled"], p["probe"], p["probe_disabled"],
             p["vise_proxy"], p["vise_proxy_off"]]
    items += [p["plugins"] / n for n in HOOKS] + [p["disabled"] / n for n in HOOKS]
    manifest = []
    for src in items:
        if src.is_file():
            name = src.name if src.parent != p["disabled"] else "disabled_" + src.name
            if src == p["probe_disabled"]:
                name = "disabled_" + src.name
            dst = dest / name
            shutil.copy2(src, dst)
            manifest.append({"file": name, "from": str(src), "sha256": sha256(dst)})
    (dest / "SHA256SUMS.txt").write_text(
        "".join(f"{m['sha256']} *{m['file']}\n" for m in manifest), encoding="utf-8")
    return manifest


def ensure_loader(vodka: Path) -> str:
    """Make the RPF layer loader active again if it was left as .disabled (run 29 incident).

    Moves the file instead of copying it: a leftover vicerpf_mods.dll.disabled next to the
    active dll shows up in the VODKA 0.9 launcher mods tab as a duplicate with a file-conflict
    badge (session 82, run 35 startup crash investigation).  backup_active() has already
    copied the binary into work/sessionNN/backup/.
    """
    p = layout(vodka)
    if p["loader"].is_file():
        if p["loader_disabled"].is_file():
            p["loader_disabled"].unlink()
        return "active"
    if p["loader_disabled"].is_file():
        p["loader_disabled"].rename(p["loader"])
        return "restored-from-disabled"
    raise FileNotFoundError(f"loader missing: {p['loader']} (and no .disabled copy)")


def ensure_vise(vodka: Path) -> str:
    """Make the VISE entry proxy (xinput1_4.dll) active before a hooked run.

    In run 48 the proxy was left as xinput1_4.dll.off, so VISE never started and hook
    v0.10.0 (detour19 state_set) was silently never loaded.  backup_active() has already
    copied the binary into work/sessionNN/backup/.  Does not touch vise.ini or plugins.
    """
    p = layout(vodka)
    if p["vise_proxy"].is_file():
        if p["vise_proxy_off"].is_file():
            p["vise_proxy_off"].unlink()
        return "active"
    if p["vise_proxy_off"].is_file():
        p["vise_proxy_off"].rename(p["vise_proxy"])
        return "restored-from-off"
    raise FileNotFoundError(
        f"VISE entry proxy missing: {p['vise_proxy']} (and no .off copy) — "
        "reinstall VISE via the VODKA launcher before enabling hooks"
    )


def enable_probe(vodka: Path, probe_src: Path | None, backup_dir: Path) -> str | None:
    p = layout(vodka)
    if probe_src is None:
        if p["probe"].is_file():
            if p["probe_disabled"].is_file():
                p["probe_disabled"].unlink()
            p["probe"].rename(p["probe_disabled"])
            return "disabled"
        return None
    if not probe_src.is_file():
        raise FileNotFoundError(probe_src)
    if p["probe_disabled"].is_file():
        shutil.copy2(p["probe_disabled"], backup_dir / ("disabled_" + PROBE))
        p["probe_disabled"].unlink()
    shutil.copy2(probe_src, p["probe"])
    return sha256(p["probe"])


def enable_hooks(vodka: Path, enable: bool, backup_dir: Path) -> dict:
    """Enable or disable the hook plugins; moves files so no active+disabled duplicate remains
    (the VODKA 0.9 launcher lists both as 'file conflict' entries)."""
    p = layout(vodka)
    out = {}
    for name in HOOKS:
        active = p["plugins"] / name
        off = p["disabled"] / name
        if enable:
            if not active.is_file():
                if not off.is_file():
                    raise FileNotFoundError(f"hook missing: {active} and {off}")
                off.rename(active)
            elif off.is_file():
                off.unlink()
            out[name] = sha256(active)
        else:
            if active.is_file():
                if off.is_file():
                    off.unlink()
                active.rename(off)
            out[name] = "disabled"
    return out


def move_logs(vodka: Path, dest: Path) -> dict:
    """Move old run logs into dest; returns {name: sha256} of moved files."""
    dest.mkdir(parents=True, exist_ok=True)
    moved = {}
    for name, path in log_paths(vodka).items():
        if path.is_file():
            moved[name] = sha256(path)
            shutil.move(str(path), str(dest / name))
    return moved


def copy_logs(vodka: Path, dest: Path) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    copied = {}
    for name, path in log_paths(vodka).items():
        if path.is_file():
            shutil.copy2(path, dest / name)
            copied[name] = sha256(dest / name)
    (dest / "SHA256SUMS.txt").write_text(
        "".join(f"{v} *{k}\n" for k, v in sorted(copied.items())), encoding="utf-8")
    return copied


def check(vodka: Path, game: Path, vicerpf_exe: Path) -> int:
    print(f"game:    {game} ({'ok' if (game / 'game_scarlett_master.exe').is_file() else 'MISSING exe'})")
    print(f"vodka:   {vodka} ({'ok' if vodka.is_dir() else 'MISSING'})")
    print(f"vicerpf: {vicerpf_exe} ({'ok' if vicerpf_exe.is_file() else 'MISSING'})")
    st = state(vodka)
    print(f"mods:    {mod_list(vicerpf_exe, vodka) if vicerpf_exe.is_file() else 'n/a'}")
    print(f"loader:  active={st['loader_active']} disabled={st['loader_disabled']}")
    print(f"probe:   active={st['probe_active']} disabled={st['probe_disabled']}")
    print(f"hooks:   active={st['hooks_active']} disabled={st['hooks_disabled']}")
    print(f"vise:    active={st['vise_active']} off={st['vise_off']}")
    print(f"audio:   {st['archive_sha256'] or 'MISSING'}")
    ok = st["loader_active"] and st["archive"]
    if not ok:
        print("STATUS: NOT READY (loader or layer archive missing)")
        return 1
    if st["hooks_active"] and not st["vise_active"]:
        print("STATUS: NOT READY (hooks active but VISE proxy disabled/missing — hooks will not load)")
        return 1
    print("STATUS: OK")
    return 0


def run_tests(tools_dir: Path) -> int:
    names = sorted(p.stem for p in tools_dir.glob("test_*.py"))
    if not names:
        print("no test_*.py found")
        return 1
    r = run([sys.executable, "-m", "unittest", *names], cwd=tools_dir)
    print(r.stdout)
    return r.returncode


def prepare(vodka: Path, game: Path, vicerpf_exe: Path, session_id: int, staging: Path | None,
            probe_src: Path | None, hooks: bool, closed: bool, notes: str,
            install=None, prepacked: Path | None = None) -> int:
    if not closed:
        print("STOP: close the game first and pass --closed")
        return 2
    folder = WORK / f"session{session_id}"
    if (folder / "session.json").exists():
        print(f"STOP: session folder already prepared: {folder}")
        return 2
    backup_dir = folder / "backup"
    prior_dir = folder / "prior"
    folder.mkdir(parents=True, exist_ok=True)
    p = layout(vodka)
    backup = backup_active(vodka, backup_dir)
    install_out = None
    if staging is not None:
        staging = staging.resolve()
        if not (staging / "vicerpf-mod.json").is_file():
            print(f"STOP: no vicerpf-mod.json in {staging}")
            return 2
        if prepacked is not None:
            # Disk-full fallback: install archives that were already rebuilt by `vicerpf mod pack`.
            # Overwrites in place (no second 28.5 GiB copy) and keeps loader/probe/hooks backups.
            src = prepacked.resolve()
            if not src.is_dir():
                print(f"STOP: no prepacked folder: {src}")
                return 2
            dst = p["mods"] / "rpf"
            for f in sorted(src.rglob("*")):
                if not f.is_file():
                    continue
                target = dst / f.relative_to(src)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, target)
            install_out = f"prepacked archives from {src}"
        else:
            cmd = [str(vicerpf_exe), "mod", "install", str(game), str(staging), "--mods", str(p["mods"]), "--layer", "vodka"]
            r = install(cmd) if install else run(cmd)
            install_out = r.stdout[-4000:]
            if r.returncode != 0:
                print("STOP: mod install failed\n" + install_out)
                return 2
    loader_state = ensure_loader(vodka)
    vise_state = ensure_vise(vodka) if hooks else None
    probe_state = enable_probe(vodka, probe_src, backup_dir)
    hooks_state = enable_hooks(vodka, hooks, backup_dir)
    moved = move_logs(vodka, prior_dir)
    st = state(vodka)
    manifest = json.loads((staging / "vicerpf-mod.json").read_text(encoding="utf-8-sig")) if staging else {}
    session = {
        "id": session_id, "state": "READY", "created": now(),
        "staging": str(staging) if staging else None,
        "version": mod_version(vicerpf_exe, vodka) if vicerpf_exe.is_file() else manifest.get("version"),
        "audio_sha256": st["archive_sha256"],
        "loader": {"state": loader_state, "sha256": sha256(p["loader"]) if p["loader"].is_file() else None},
        "vise": {"state": vise_state, "active": st["vise_active"], "off": st["vise_off"],
                 "sha256": st["vise_sha256"]},
        "probe": probe_state, "hooks": hooks_state,
        "prior": moved, "backup": backup, "notes": notes,
        "install_output_tail": install_out,
    }
    (folder / "session.json").write_text(json.dumps(session, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: session[k] for k in ("id", "state", "version", "audio_sha256", "loader", "vise", "probe", "hooks")},
                     indent=2, ensure_ascii=False))
    print(f"READY: {folder}. Owner may launch the game now; after closing run: session.py finish --closed")
    return 0


def finish(vodka: Path, session_id: int, closed: bool, notes: str) -> int:
    if not closed:
        print("STOP: close the game first and pass --closed")
        return 2
    folder = WORK / f"session{session_id}"
    sf = folder / "session.json"
    if not sf.is_file():
        print(f"STOP: no session.json in {folder}")
        return 2
    session = json.loads(sf.read_text(encoding="utf-8"))
    backup_dir = folder / "backup"
    logs = copy_logs(vodka, folder / "logs")
    enable_probe(vodka, None, backup_dir)
    enable_hooks(vodka, False, backup_dir)
    st = state(vodka)
    session.update({
        "state": "CLOSED", "closed": now(), "audio_sha256_after": st["archive_sha256"],
        "archive_unchanged": st["archive_sha256"] == session.get("audio_sha256"),
        "logs": logs, "diagnostics_active": {"probe": st["probe_active"], "hooks": st["hooks_active"]},
        "loader_active": st["loader_active"], "notes_after": notes,
    })
    sf.write_text(json.dumps(session, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: session[k] for k in ("id", "state", "archive_unchanged", "loader_active",
                                               "diagnostics_active", "logs")}, indent=2, ensure_ascii=False))
    print(f"CLOSED: logs in {folder / 'logs'}; diagnostics disabled; loader stays active")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vodka", type=Path, default=DEFAULT_VODKA)
    ap.add_argument("--game", type=Path, default=DEFAULT_GAME)
    ap.add_argument("--vicerpf", type=Path, default=DEFAULT_VICERPF)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("tests")
    p = sub.add_parser("prepare")
    p.add_argument("--id", type=int, default=None, help="session number (default: next in work/)")
    p.add_argument("--staging", type=Path, help="mod staging folder with vicerpf-mod.json")
    p.add_argument("--prepacked", type=Path, help="install already rebuilt archives from this folder instead of rebuilding (disk-full fallback)")
    p.add_argument("--probe", type=Path, help="probe DLL to activate (omit = keep probe disabled)")
    p.add_argument("--no-hooks", action="store_true", help="disable hooks instead of enabling them")
    p.add_argument("--closed", action="store_true", help="confirm the game is closed")
    p.add_argument("--notes", default="")
    f = sub.add_parser("finish")
    f.add_argument("--id", type=int, default=None, help="session number (default: latest READY)")
    f.add_argument("--closed", action="store_true", help="confirm the game is closed")
    f.add_argument("--notes", default="")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return check(a.vodka, a.game, a.vicerpf)
    if a.cmd == "tests":
        return run_tests(MOD / "tools")
    if a.cmd == "prepare":
        sid = a.id if a.id is not None else next_session_id(WORK)
        return prepare(a.vodka, a.game, a.vicerpf, sid, a.staging, a.probe, not a.no_hooks, a.closed, a.notes,
                       prepacked=a.prepacked)
    if a.cmd == "finish":
        sid = a.id
        if sid is None:
            ready = []
            for sf in WORK.glob("session*/session.json"):
                try:
                    d = json.loads(sf.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                if d.get("state") == "READY":
                    ready.append(d.get("id", 0))
            if not ready:
                print("STOP: no READY session found")
                return 2
            sid = max(ready)
        return finish(a.vodka, sid, a.closed, a.notes)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
