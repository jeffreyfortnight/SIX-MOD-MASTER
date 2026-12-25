#!/usr/bin/env python3
"""Stock integrity gate (anti-regression rule 2 / 8).

Verifies that a staging layer (base-layer v0.47.0, editor_build output or a staging directory)
does NOT modify or remove stock objects in `music_common` / `sounds_common`, except for the
allowed append to the class-14 station list (`0x14DA885C`): the byte counter at `+5` grows by
N >= min_added stations and exactly N 4-byte refs are appended at the end. Also checks that
`ext` / `sref` tables keep the stock prefix and section tables stay identical.

Game folder is ONLY READ. Writes nothing unless --fetch-base / --fetch-only (writes the two
reference files into --base, default work/stock-base/) or --json is passed.

Usage:
  python stock_integrity.py --fetch-only
  python stock_integrity.py --staging work/base-layer-v0.47.0
  python stock_integrity.py --staging <staging> --json work/build/stock-integrity.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO = MOD.parents[1]
sys.path.insert(0, str(HERE))
import native_author as na

ENTRY_MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
ENTRY_SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
CLASS14 = 0x14DA885C
BASE_MUSIC_NAME = "music_common.dat86.rel"
BASE_SOUNDS_NAME = "sounds_common.dat166.rel"
ALLOWED_CHANGED = {CLASS14: "class-14 station list append"}


def validate_class14_diff(b14: bytes, s14: bytes, min_added: int = 1) -> dict:
    """Pure check of class-14 bytes: header/prefix preserved, count delta == appended refs / 4."""
    out = {
        "base_size": len(b14),
        "staging_size": len(s14),
        "base_count": b14[5] if len(b14) > 5 else None,
        "staging_count": s14[5] if len(s14) > 5 else None,
        "added_count": 0,
        "appended_hex": "",
        "ok": False,
        "reason": "",
    }
    if len(b14) < 6 or len(s14) < 6:
        out["reason"] = "class-14 object shorter than 6 bytes"
        return out
    if min_added < 0:
        raise ValueError("min_added must be >= 0")
    delta = s14[5] - b14[5]
    out["added_count"] = delta
    out["appended_hex"] = s14[len(b14):].hex()
    if delta < min_added:
        out["reason"] = f"count delta {delta} < min_added {min_added} (wrap-around or missing stations)"
        return out
    if s14[:5] != b14[:5] or s14[6:len(b14)] != b14[6:]:
        out["reason"] = "class-14 bytes outside count byte and appended tail changed"
        return out
    if len(s14) - len(b14) != 4 * delta:
        out["reason"] = f"byte size delta {len(s14) - len(b14)} != 4 * count delta ({4 * delta})"
        return out
    out["ok"] = True
    return out


def check_resource(base_meta, st_meta, is_sounds: bool) -> dict:
    changed, removed = [], []
    for o in base_meta.objects:
        j = st_meta.by_hash.get(o.hash)
        if j is None:
            removed.append({"hash": f"{o.hash:08x}", "cls": o.cls, "size": o.size})
            continue
        so = st_meta.objects[j]
        if so.cls != o.cls or so.size != o.size or base_meta.obj_bytes(o) != st_meta.obj_bytes(so):
            changed.append({"hash": f"{o.hash:08x}", "cls": o.cls, "base_size": o.size, "staging_size": so.size})
    added = [{"hash": f"{o.hash:08x}", "cls": o.cls, "size": o.size}
             for o in st_meta.objects if o.hash not in base_meta.by_hash]
    res = {"base_objects": len(base_meta.objects), "staging_objects": len(st_meta.objects),
           "removed": removed, "changed": changed, "added": added,
           "sections_identical": base_meta.sections == st_meta.sections}
    if is_sounds:
        try:
            _, rb = na.sound_ref_table(base_meta)
            _, rs = na.sound_ref_table(st_meta)
            res["sref_rows"] = {"base": len(rb), "staging": len(rs),
                                "prefix_identical": rb == rs[:len(rb)], "added": len(rs) - len(rb)}
        except Exception as exc:  # pragma: no cover - defensive guard for malformed sref
            res["sref_rows"] = {"error": str(exc), "prefix_identical": False}
    else:
        res["ext_rows"] = {"base": len(base_meta.ext), "staging": len(st_meta.ext),
                           "prefix_identical": base_meta.ext == st_meta.ext[:len(base_meta.ext)],
                           "added": len(st_meta.ext) - len(base_meta.ext)}
    return res


def collect_problems(out: dict) -> list[str]:
    problems: list[str] = []
    for tag in ("music", "sounds"):
        r = out[tag]
        if r["removed"]:
            problems.append(f"{tag}: removed stock objects {len(r['removed'])}")
        for c in r["changed"]:
            if int(c["hash"], 16) not in ALLOWED_CHANGED:
                problems.append(f"{tag}: stock object changed {c['hash']} cls {c['cls']}")
        if not r.get("sections_identical", False):
            problems.append(f"{tag}: sections changed")
    for key, sub in (("music", "ext_rows"), ("sounds", "sref_rows")):
        if key == "sounds" and "error" in out[key].get(sub, {}):
            problems.append(f"sounds: sref table unreadable ({out[key][sub]['error']})")
        elif not out[key][sub]["prefix_identical"]:
            problems.append(f"{key}: {sub} prefix changed")
    if not out["class14_diff"]["ok"]:
        problems.append("class-14 change invalid: " + out["class14_diff"]["reason"])
    return problems


def resolve_rel(staging: Path, entry: str) -> Path:
    direct = staging / entry
    if direct.is_file():
        return direct
    alt = staging / Path(entry).name
    if alt.is_file():
        return alt
    raise FileNotFoundError(f"{entry} not found under {staging}")


def fetch_base(base_dir: Path, game_dir: Path, vicerpf: Path) -> list[dict]:
    exe = game_dir / "game_scarlett_master.exe"
    if not vicerpf.is_file():
        raise FileNotFoundError(f"vicerpf not found: {vicerpf}")
    if not exe.is_file():
        raise FileNotFoundError(f"game executable not found: {exe}")
    base_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for rel, name in ((ENTRY_MUSIC, BASE_MUSIC_NAME), (ENTRY_SOUNDS, BASE_SOUNDS_NAME)):
        r = subprocess.run(
            [str(vicerpf), "cat", rel, "--exe", str(exe), "--layer", "victory"],
            cwd=str(game_dir), capture_output=True, timeout=600,
        )
        if r.returncode != 0 or not r.stdout:
            raise RuntimeError(f"vicerpf cat {rel} failed rc={r.returncode}: {r.stderr[:300]!r}")
        target = base_dir / name
        target.write_bytes(r.stdout)
        na.Meta.load(target)  # validate parse immediately
        written.append({"file": str(target), "bytes": len(r.stdout),
                        "sha256": hashlib.sha256(r.stdout).hexdigest()})
    return written


def _default_vicerpf() -> Path:
    env = os.environ.get("SIX_VICERPF")
    if env:
        return Path(env)
    patched = REPO / "work" / "vicerpf-src" / "target" / "release" / "vicerpf.exe"
    if patched.is_file():
        return patched
    return REPO / "tools" / "bin" / "vicerpf" / "vicerpf.exe"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Stock integrity gate (N stations, prefix & stock byte checks)")
    ap.add_argument("--staging", type=Path, default=Path(os.environ.get("SIX_BASE_STAGING", str(REPO / "work" / "base-layer-v0.47.0"))))
    ap.add_argument("--base", type=Path, default=Path(os.environ.get("SIX_STOCK_BASE", str(REPO / "work" / "stock-base"))))
    ap.add_argument("--game", type=Path, default=Path(os.environ.get("SIX_GAME_DIR", str(REPO.parent / "jeff_alpha_project"))))
    ap.add_argument("--vicerpf", type=Path, default=_default_vicerpf())
    ap.add_argument("--min-added", type=int, default=1, help="minimum stations appended to class-14 (default 1)")
    ap.add_argument("--fetch-base", action="store_true", help="refresh stock reference files from game, then run check")
    ap.add_argument("--fetch-only", action="store_true", help="only refresh stock reference files and exit")
    ap.add_argument("--json", type=Path, default=None, help="optional path to write full JSON report (default: no file)")
    a = ap.parse_args(argv)

    try:
        if a.fetch_base or a.fetch_only:
            written = fetch_base(a.base, a.game, a.vicerpf)
            print(json.dumps({"fetched_base": written}, indent=1))
            if a.fetch_only:
                return 0
        bm = na.Meta.load(a.base / BASE_MUSIC_NAME)
        bs = na.Meta.load(a.base / BASE_SOUNDS_NAME)
        sm = na.Meta.load(resolve_rel(a.staging, ENTRY_MUSIC))
        ss = na.Meta.load(resolve_rel(a.staging, ENTRY_SOUNDS))
        b14 = bm.obj_bytes(bm.objects[bm.by_hash[CLASS14]])
        s14 = sm.obj_bytes(sm.objects[sm.by_hash[CLASS14]])
        out = {"schema": "stock-integrity/2", "staging": str(a.staging), "base": str(a.base),
               "music": check_resource(bm, sm, False), "sounds": check_resource(bs, ss, True),
               "class14_diff": validate_class14_diff(b14, s14, min_added=a.min_added)}
    except Exception as exc:
        print(f"STOCK INTEGRITY: FAIL — {type(exc).__name__}: {exc}")
        return 1

    problems = collect_problems(out)
    out["problems"] = problems
    out["PASS"] = not problems
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    summary = {
        "PASS": out["PASS"],
        "problems": problems,
        "class14": {k: v for k, v in out["class14_diff"].items() if k != "appended_hex"},
        "music_changed": out["music"]["changed"],
        "music_added": len(out["music"]["added"]),
        "sounds_changed": out["sounds"]["changed"],
        "sounds_added": len(out["sounds"]["added"]),
    }
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    print("STOCK INTEGRITY:", "PASS" if out["PASS"] else "FAIL — DO NOT RUN THE GAME")
    return 0 if out["PASS"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
