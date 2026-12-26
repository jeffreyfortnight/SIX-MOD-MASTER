#!/usr/bin/env python3
"""work/ hygiene: prune dead scratch so the disk does not fill up. DRY-RUN by default.

Policy (docs/WORK_HYGIENE.md): keep the current session (if any), an explicit --rollback
staging (and its session), the active probe, `work/build` (compiled hooks), `work/vicerpf-src`
(patched vicerpf), plus `base-layer-*` (clean stock base-layer-stock and the old v0.47.0 layer
used by SIX Radio Editor), `work/stock-base` (stock baseline for stock_integrity.py + stock
binary cache), `work/stock-icons` (24 stock station icons for the bundled runtime) and
`work/cache` — base layers, stock inputs and tool caches are ALWAYS protected and never pruned. `work/re`
(RE dumps / Ghidra project) is kept only with --keep-re (or an explicit --keep work/re).

SAFETY: only ever touches paths under --work; never the game folder, VODKA, or git-tracked files
outside work/. Refuses symlinks escaping work/ and never follows them. Dry-run prints the plan +
bytes; nothing is deleted without --apply. With --apply removes files bottom-up via os.unlink
and empty dirs via os.rmdir (no shutil.rmtree, so trash shims do not abort the whole run), and
reports any file that could not be removed.

Usage:
  python tools/work_hygiene.py --work work --keep-re
  python tools/work_hygiene.py --work work --keep-re --apply
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


def dir_bytes(p: Path) -> int:
    t = 0
    for r, _, fs in os.walk(p):
        for f in fs:
            try:
                t += (Path(r) / f).stat().st_size
            except OSError:
                pass
    return t


def latest_session(work: Path):
    best = None
    for sf in work.glob("session*/session.json"):
        try:
            n = int(sf.parent.name.replace("session", ""))
        except ValueError:
            continue
        if best is None or n > best[0]:
            best = (n, sf.parent, sf)
    return best


def remove_tree_files(target: Path) -> list[str]:
    """Remove files bottom-up, then empty directories. Returns error strings (never raises)."""
    errors: list[str] = []
    if target.is_symlink() or target.is_file():
        try:
            target.unlink()
        except OSError as e:
            errors.append(f"{target}: {e}")
        return errors
    for root, dirs, files in os.walk(target, topdown=False, followlinks=False):
        for f in files:
            p = Path(root) / f
            try:
                p.unlink()
            except OSError as e:
                errors.append(f"{p}: {e}")
        for d in dirs:
            p = Path(root) / d
            try:
                if p.is_symlink():
                    p.unlink()
                else:
                    p.rmdir()
            except OSError as e:
                errors.append(f"{p}: {e}")
    try:
        target.rmdir()
    except OSError as e:
        errors.append(f"{target}: {e}")
    return errors


def build_plan(work: Path, extra_keep: list[str], rollback: str | None,
               keep_re: bool, keep_vicerpf: bool = True) -> tuple[set[Path], list[Path]]:
    keeps: set[Path] = set()

    def add(p) -> None:
        q = Path(p).resolve()
        if q == work or work in q.parents:
            keeps.add(q)
        else:
            print("SKIP keep outside work:", q)

    for k in extra_keep:
        add(k)
    # Base layers (work/base-layer-stock, base-layer-v0.47.0, ...), the stock baseline, stock
    # icons and tool caches are permanent working inputs.
    for child in work.iterdir():
        if child.is_dir() and (child.name.startswith("base-layer-")
                               or child.name in ("cache", "stock-base", "stock-icons")):
            add(child)
    add(work / "build")
    ls = latest_session(work)
    if ls:
        add(ls[1])
        try:
            st = json.loads(ls[2].read_text(encoding="utf-8")).get("staging")
            if st:
                add(st)
        except Exception:
            pass
    if rollback:
        add(rollback)
        rp = Path(rollback).resolve()
        for par in rp.parents:
            if par.parent == work and par.name.startswith("session"):
                add(par)
    if keep_re:
        add(work / "re")
    # Patched vicerpf source + binary is required by session.py / gates; always keep.
    add(work / "vicerpf-src")
    probe_dir = work / "probe"
    if probe_dir.is_dir():
        dlls = sorted(probe_dir.glob("*.dll"), key=lambda p: p.stat().st_mtime)
        if dlls:
            add(dlls[-1])

    def is_kept(p: Path) -> bool:
        return any(p == k or k in p.parents for k in keeps)

    def leads(p: Path) -> bool:
        return any(p in k.parents for k in keeps)

    plan: list[Path] = []

    def walk(d: Path) -> None:
        for e in sorted(d.iterdir()):
            if e.is_symlink():
                tgt = e.resolve()
                if work not in tgt.parents and tgt != work:
                    continue
            if is_kept(e):
                continue
            if leads(e):
                if e.is_dir() and not e.is_symlink():
                    walk(e)
                continue
            plan.append(e)

    walk(work)
    return keeps, plan


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work", default="work")
    ap.add_argument("--keep", action="append", default=[])
    ap.add_argument("--rollback", help="the ONE rollback staging to preserve")
    ap.add_argument("--keep-re", action="store_true", help="preserve work/re (RE dumps / Ghidra project)")
    ap.add_argument("--keep-vicerpf", action="store_true", help="preserved by default (flag kept for compatibility)")
    ap.add_argument("--apply", action="store_true", help="actually delete (default: dry-run)")
    a = ap.parse_args()
    work = Path(a.work).resolve()
    if not work.is_dir():
        print("STOP: no work dir", work)
        return 2
    keeps, plan = build_plan(work, a.keep, a.rollback, a.keep_re, a.keep_vicerpf)
    if not keeps:
        print("STOP: empty keep set (refusing to wipe work/)")
        return 2

    total = sum(dir_bytes(e) if e.is_dir() and not e.is_symlink() else e.stat().st_size for e in plan)
    print("KEEP:", *(str(k.relative_to(work)) for k in sorted(keeps)), sep="\n  ")
    print(f"\n{'APPLY' if a.apply else 'DRY-RUN'}: {len(plan)} dead entries, {total / 1e9:.2f} GB")
    for e in plan:
        sz = dir_bytes(e) if e.is_dir() and not e.is_symlink() else e.stat().st_size
        print(f"  {'del' if a.apply else 'would del'} {e.relative_to(work)}  ({sz / 1e6:.1f} MB)")

    if a.apply:
        errors: list[str] = []
        for e in plan:
            r = e.resolve()
            if r != e and work not in r.parents:
                print("REFUSE outside work:", r)
                continue
            if work not in e.parents:
                print("REFUSE outside work:", e)
                continue
            errors.extend(remove_tree_files(e))
        if errors:
            print(f"PARTIAL: {len(errors)} item(s) could not be removed:")
            for err in errors[:20]:
                print("  !", err)
            return 1
        print(f"FREED ~{total / 1e9:.2f} GB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
