#!/usr/bin/env python3
"""Build dbg-TL1 staging for run52: debug instrumentation, NOT a fix / NOT v0.41.0.

One variable: OUR music tracklist 0x0F1BFFD1 in music_common (schema 86) changes from
2 entries to 1 entry.  Before: rows [98219 -> our track 0x29C9079D, 9437 -> stock
2 PHONES track 0x3FDE28E0].  After: count=1, row 0 stays our track, row 1 is zeroed
and its relocation is dropped.  Stock stations (and every stock TL) are untouched.

Why: the wrapper planner then has only our track to choose for our station, so the
track/voice path repeats every cycle; run52 observes A1/A2 more often.  The change is
reversible by preparing the normal v0.40.0 staging again.

Usage:
  python build_dbg_tl1.py [--src work/session92/staging-v0.40.0]
                          [--dst work/session104/staging-dbg-TL1]
                          [--report work/session104/gates/dbg_tl1_build.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import struct
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO = MOD.parents[1]
sys.path.insert(0, str(HERE))
import native_author as na

WORK = REPO / "work"
MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
MAN = "vicerpf-mod.json"
SRC_VERSION = "0.40.0"
SRC_MUSIC_SHA256 = "80ec42d3d073beac6f7345afa4a4f320d815b99895abb305d021ea1526553856"
OUR_STATION = 0xEC536D31
OUR_TL = 0x0F1BFFD1
OUR_TRACK = 0x29C9079D
TWO_PHONES = 0x3FDE28E0
OUR_ROW = 98219
TWO_PHONES_ROW = 9437
STATION_TL_FIELD = 0x40
TL_COUNT_FIELD = 0x48
TL_ROW0_FIELD = 0x4C
TL_ROW1_FIELD = 0x50
NEW_DESCRIPTION = (
    "POSHLAYA MOLLY / dbg-TL1 (debug instrumentation, NOT a fix): "
    "{version} + our tracklist 0x0F1BFFD1 count 2 -> 1; row 1 (stock 2 PHONES) removed "
    "from OUR station only; stocks/audio/AWC/BankSizes unchanged; reversible via normal staging."
)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def tree(root: Path) -> dict[str, str]:
    if not root.is_dir():
        raise na.NativeError("missing staging directory")
    files: dict[str, str] = {}
    for d, dirs, names in os.walk(root, onerror=lambda e: (_ for _ in ()).throw(e)):
        for n in dirs + names:
            if (Path(d) / n).is_symlink():
                raise na.NativeError("link/reparse point")
        for n in names:
            p = Path(d) / n
            if not p.is_file():
                raise na.NativeError("not a regular file")
            files[p.relative_to(root).as_posix()] = sha(p.read_bytes())
    return files


def tail_layout(m: na.Meta) -> tuple[int, int, int]:
    """Return (ext_rel_count_off, ext_rel_entries_off, ext_rel_count) in raw file offsets."""
    raw = m.raw
    p = m.index_end
    for _ in range(3):
        n = struct.unpack_from("<I", raw, p)[0]
        p += 4 + 4 * n
    n_ext = struct.unpack_from("<I", raw, p)[0]
    p += 4 + 8 * n_ext
    count_off = p
    n_rel = struct.unpack_from("<I", raw, p)[0]
    entries_off = p + 4
    if entries_off + 4 * n_rel != len(raw):
        raise na.NativeError("relocation table does not end the file")
    if n_rel != len(m.ext_rel):
        raise na.NativeError("relocation count mismatch")
    return count_off, entries_off, n_rel


def plan_music(raw: bytes) -> tuple[bytes, dict]:
    m = na.Meta(raw, "v0.40.0-music")
    if m.schema != na.SCHEMA_MUSIC:
        raise na.NativeError(f"schema {m.schema} != {na.SCHEMA_MUSIC}")
    if OUR_STATION not in m.by_hash or OUR_TL not in m.by_hash:
        raise na.NativeError("our station/TL missing")
    st = m.objects[m.by_hash[OUR_STATION]]
    if st.cls != 16:
        raise na.NativeError("our station is not class 16")
    sb = m.obj_bytes(st)
    st_row = struct.unpack_from("<I", sb, STATION_TL_FIELD)[0]
    if 8 + st.off + STATION_TL_FIELD not in m.ext_rel:
        raise na.NativeError("station +0x40 is not relocated")
    if st_row >= len(m.ext) or m.ext[st_row] != (OUR_TL, 4):
        raise na.NativeError(f"station +0x40 row {st_row} is not our TL")

    tl = m.objects[m.by_hash[OUR_TL]]
    if tl.cls != 17:
        raise na.NativeError("our TL is not class 17")
    tb = m.obj_bytes(tl)
    if tb[1] != 0x04:
        raise na.NativeError(f"unexpected TL byte1 0x{tb[1]:02x}")
    count = struct.unpack_from("<I", tb, TL_COUNT_FIELD)[0]
    rows = list(struct.unpack_from("<II", tb, TL_ROW0_FIELD))
    if count != 2 or rows != [OUR_ROW, TWO_PHONES_ROW]:
        raise na.NativeError(f"unexpected TL before state: count={count} rows={rows}")
    for row, expected in ((OUR_ROW, OUR_TRACK), (TWO_PHONES_ROW, TWO_PHONES)):
        if row >= len(m.ext) or m.ext[row] != (expected, 4):
            raise na.NativeError(f"ext row {row} is not ({expected:#x}, 4)")
        if expected not in m.by_hash or m.objects[m.by_hash[expected]].cls != 15:
            raise na.NativeError(f"target {expected:#x} is not class 15")
    row0_file = 8 + tl.off + TL_ROW0_FIELD
    row1_file = 8 + tl.off + TL_ROW1_FIELD
    count_file = 8 + tl.off + TL_COUNT_FIELD
    if m.ext_rel.count(row0_file) != 1 or m.ext_rel.count(row1_file) != 1:
        raise na.NativeError("TL row relocations are not present exactly once")
    rel_idx = m.ext_rel.index(row1_file)
    rel_count_off, rel_entries_off, n_rel = tail_layout(m)
    rel_entry_file = rel_entries_off + 4 * rel_idx
    if struct.unpack_from("<I", raw, rel_entry_file)[0] != row1_file:
        raise na.NativeError("relocation entry mismatch")

    out = bytearray(raw)
    struct.pack_into("<I", out, rel_count_off, n_rel - 1)
    struct.pack_into("<I", out, count_file, 1)
    struct.pack_into("<I", out, row1_file, 0)
    expected = bytes(out[:rel_entry_file] + out[rel_entry_file + 4:])
    out = expected

    after = na.Meta(out, "dbg-TL1-music")
    if after.schema != m.schema or after.index != m.index or after.ext != m.ext:
        raise na.NativeError("read-back: schema/index/ext changed")
    if after.ext_rel != m.ext_rel[:rel_idx] + m.ext_rel[rel_idx + 1:]:
        raise na.NativeError("read-back: relocation table differs")
    if len(out) != len(raw) - 4:
        raise na.NativeError("read-back: length != -4")
    for old, new in zip(m.objects, after.objects):
        if (old.hash, old.off, old.size, old.cls) != (new.hash, new.off, new.size, new.cls):
            raise na.NativeError("read-back: object index changed")
        if old.hash != OUR_TL and m.obj_bytes(old) != after.obj_bytes(new):
            raise na.NativeError(f"read-back: object 0x{old.hash:08x} changed")
    tl2 = after.objects[after.by_hash[OUR_TL]]
    tb2 = after.obj_bytes(tl2)
    if struct.unpack_from("<I", tb2, TL_COUNT_FIELD)[0] != 1:
        raise na.NativeError("read-back: count != 1")
    if struct.unpack_from("<I", tb2, TL_ROW0_FIELD)[0] != OUR_ROW:
        raise na.NativeError("read-back: row0 != our row")
    if struct.unpack_from("<I", tb2, TL_ROW1_FIELD)[0] != 0:
        raise na.NativeError("read-back: row1 not cleared")
    if 8 + tl2.off + TL_ROW1_FIELD in after.ext_rel:
        raise na.NativeError("read-back: row1 relocation still present")
    if m.ext[OUR_ROW] != (OUR_TRACK, 4) or m.objects[m.by_hash[OUR_TRACK]].cls != 15:
        raise na.NativeError("read-back: our row does not resolve to our class-15 track")
    info = {
        "music_schema": m.schema, "music_bytes_before": len(raw), "music_bytes_after": len(out),
        "music_sha256_before": sha(raw), "music_sha256_after": sha(out),
        "station": f"0x{OUR_STATION:08x}", "station_tl_ext_row": st_row,
        "tl": f"0x{OUR_TL:08x}", "tl_data_offset": f"0x{tl.off:x}",
        "tl_file_offset": f"0x{8 + tl.off:x}", "tl_count": [2, 1],
        "tl_rows_before": [OUR_ROW, TWO_PHONES_ROW], "tl_rows_after": [OUR_ROW],
        "tl_row_hashes_before": [f"0x{OUR_TRACK:08x}", f"0x{TWO_PHONES:08x}"],
        "tl_row0_target": f"0x{OUR_TRACK:08x}", "removed_row": TWO_PHONES_ROW,
        "removed_row_target": f"0x{TWO_PHONES:08x}",
        "count_file_offset": f"0x{count_file:x}", "row1_file_offset": f"0x{row1_file:x}",
        "removed_relocation_index": rel_idx, "removed_relocation_file_offset": f"0x{row1_file:x}",
        "removed_relocation_table_entry": f"0x{rel_entry_file:x}",
        "ext_rel_count": [n_rel, n_rel - 1],
    }
    return out, info


def build(src: Path, dst: Path, expect_version: str = SRC_VERSION) -> dict:
    src, dst = src.resolve(), dst.resolve()
    if dst.exists():
        raise na.NativeError(f"output already exists: {dst}")
    if WORK not in dst.parents:
        raise na.NativeError("output must be under work/")
    manifest = json.loads((src / MAN).read_text(encoding="utf-8-sig"))
    if manifest.get("version") != expect_version:
        raise na.NativeError(f"manifest version {manifest.get('version')} != {expect_version}")
    raw = (src / MUSIC).read_bytes()
    if sha(raw) != SRC_MUSIC_SHA256:
        raise na.NativeError(f"source music sha {sha(raw)} != pinned v0.40.0 sha")
    out, info = plan_music(raw)

    before_tree = tree(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        stage = Path(tmp) / "copy"
        shutil.copytree(src, stage)
        (stage / MUSIC).write_bytes(out)
        description = NEW_DESCRIPTION.format(version=manifest["version"])
        manifest["description"] = description
        (stage / MAN).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        after_tree = tree(stage)
        changed = sorted(k for k in after_tree if before_tree.get(k) != after_tree[k])
        if changed != sorted([MUSIC, MAN]):
            raise na.NativeError(f"unexpected changed set {changed}")
        if any(k not in after_tree for k in before_tree):
            raise na.NativeError("a source file is missing")
        stage.rename(dst)
    if tree(src) != before_tree:
        raise na.NativeError("source staging changed during build")
    info.update(status="STAGED_ONLY", src=str(src), dst=str(dst), changed_files=changed,
                files=len(after_tree), manifest_version=manifest["version"],
                manifest_description=description, readback="PASS", tree_readback="PASS",
                source_unchanged="PASS",
                one_variable="our TL 0x0F1BFFD1 count 2 -> 1 (stock 2 PHONES row removed from our station only)")
    return info


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=WORK / "session92/staging-v0.40.0")
    ap.add_argument("--dst", type=Path, default=WORK / "session104/staging-dbg-TL1")
    ap.add_argument("--report", type=Path, default=WORK / "session104/gates/dbg_tl1_build.json")
    ap.add_argument("--expect-version", default=SRC_VERSION, help="manifest version expected in --src")
    a = ap.parse_args()
    info = build(a.src, a.dst, a.expect_version)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: info[k] for k in ("status", "readback", "tree_readback", "one_variable", "changed_files",
                                           "music_sha256_after")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
