#!/usr/bin/env python3
"""work/ hygiene: prune dead scratch so the disk does not fill up. DRY-RUN by default.

Policy (docs/WORK_HYGIENE.md): keep only the working set -- the current session, the ONE
rollback backup (staging + its session), the active staging, the active probe, the patched
vicerpf.exe, and (optionally) an in-progress RE project. Everything else under work/ that is
not on a kept branch is dead scratch (superseded stagings, old sessions, prior/, old backups,
downloads, prep, extracted game files) and is removed with --apply.

SAFETY: only ever touches paths under --work; never the game folder, VODKA, git-tracked files
or owner assets/. Refuses symlinks that escape work/. Dry-run prints the plan + freed bytes;
nothing is deleted without --apply. Run at the end of every session.

Usage:
  python work_hygiene.py --work work --keep work/session90 --keep work/probe/konchelga_probe_v0.27.0.dll \
      --rollback work/session76/staging-v0.35.0 --keep-re --apply
"""
from __future__ import annotations
import argparse, json, os, shutil, sys
from pathlib import Path

def dir_bytes(p: Path) -> int:
    t = 0
    for r, _, fs in os.walk(p):
        for f in fs:
            try: t += (Path(r) / f).stat().st_size
            except OSError: pass
    return t

def latest_session(work: Path):
    best = None
    for sf in work.glob("session*/session.json"):
        n = int(sf.parent.name.replace("session", ""))
        if best is None or n > best[0]: best = (n, sf.parent, sf)
    return best

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="work"); ap.add_argument("--keep", action="append", default=[])
    ap.add_argument("--rollback", help="the ONE rollback staging to preserve")
    ap.add_argument("--keep-re", action="store_true", help="preserve work/re (in-progress RE)")
    ap.add_argument("--keep-vicerpf", action="store_true", help="preserve work/vicerpf-src")
    ap.add_argument("--apply", action="store_true", help="actually delete (default: dry-run)")
    a = ap.parse_args()
    work = Path(a.work).resolve()
    if not work.is_dir(): print("STOP: no work dir", work); return 2
    keeps = set()
    def add(p):
        q = Path(p).resolve()
        if q == work or work in q.parents: keeps.add(q)
        else: print("SKIP keep outside work:", q)
    for k in a.keep: add(k)
    ls = latest_session(work)
    if ls:
        add(ls[1])
        try:
            st = json.loads(ls[2].read_text(encoding="utf-8")).get("staging")
            if st: add(st)
        except Exception: pass
    if a.rollback:
        add(a.rollback)
        rp = Path(a.rollback).resolve()
        for par in rp.parents:
            if par.parent == work and par.name.startswith("session"): add(par)
    if a.keep_re: add(work / "re")
    if a.keep_vicerpf: add(work / "vicerpf-src")
    probe_dir = work / "probe"
    if probe_dir.is_dir():
        dlls = sorted(probe_dir.glob("*.dll"), key=lambda p: p.stat().st_mtime)
        if dlls: add(dlls[-1])
    if not keeps: print("STOP: empty keep set (refusing to wipe work/)"); return 2

    def is_kept(p): return any(p == k or k in p.parents for k in keeps)
    def leads(p): return any(p in k.parents for k in keeps)
    plan = []
    def walk(d):
        for e in sorted(d.iterdir()):
            if e.is_symlink():
                tgt = e.resolve()
                if work not in tgt.parents and tgt != work: continue
            if is_kept(e): continue
            if leads(e):
                if e.is_dir(): walk(e)
                continue
            plan.append(e)
    walk(work)
    total = sum(dir_bytes(e) if e.is_dir() else e.stat().st_size for e in plan)
    print("KEEP:", *(str(k.relative_to(work)) for k in sorted(keeps)), sep="\n  ")
    print(f"\n{'APPLY' if a.apply else 'DRY-RUN'}: {len(plan)} dead entries, {total/1e9:.2f} GB")
    for e in plan:
        sz = dir_bytes(e) if e.is_dir() else e.stat().st_size
        print(f"  {'DEL' if a.apply else 'would del'} {e.relative_to(work)}  ({sz/1e6:.1f} MB)")
    if a.apply:
        for e in plan:
            r = e.resolve()
            if work not in r.parents: print("REFUSE outside work:", r); continue
            if e.is_dir() and not e.is_symlink(): shutil.rmtree(e)
            else: e.unlink()
        print(f"FREED ~{total/1e9:.2f} GB")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
