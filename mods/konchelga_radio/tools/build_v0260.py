#!/usr/bin/env python3
"""Build v0.26.0 on top of v0.25.0 staging (session 60, run 20): ONE variable.

Only the two entry rows of OUR class-17 tracklist 0x0F1BFFD1 (byte1=0x04, count=2) change:
  row 98219 (our class-15 0x29C9079D) -> row 9437 (stock class-15 0x3FDE28E0, sound 0x9FDF8718, 213991 ms)
  row 98220 (our class-15 0x8F405242) -> row 9433 (stock class-15 0x7E1DE288, sound 0x9D08BC7A, 151590 ms)
Both stock rows belong to Flash FM's music tracklist 0xE4A0C04A (71 tracks). Everything else is
byte-identical to v0.25.0 (our class-16, slots, stock TLs, pairs, class-14 142, our banks/AWC/class-19
stay installed but unused).

Usage: python build_v0260.py [--src ...] [--dst ...] [--report ...]
"""
from __future__ import annotations
import argparse, hashlib, json, shutil, struct, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; MOD = HERE.parent; REPO = MOD.parents[1]
sys.path.insert(0, str(HERE))
import native_author as na

MUSIC_ENTRY = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
TL_HASH = 0x0F1BFFD1
OLD_ROWS = [98219, 98220]
NEW_ROWS = [9437, 9433]
EXPECT_CLASS15 = [0x3FDE28E0, 0x7E1DE288]

def sha(b): return hashlib.sha256(b).hexdigest()

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(REPO / "work/konchelga-native/staging-v0.25.0"))
    ap.add_argument("--dst", default=str(REPO / "work/konchelga-native/staging-v0.26.0"))
    ap.add_argument("--report", default=str(MOD / "evidence/build-v0260.json"))
    a = ap.parse_args()
    src, dst = Path(a.src), Path(a.dst)
    if dst.exists(): shutil.rmtree(dst)
    shutil.copytree(src, dst)
    path = dst / MUSIC_ENTRY
    raw = bytearray(path.read_bytes())
    m = na.Meta(bytes(raw), "v0.25.0")
    if m.schema != na.SCHEMA_MUSIC: raise na.NativeError("not schema 86")
    tl = m.objects[m.by_hash[TL_HASH]]
    if tl.cls != 17 or tl.size != 200 or raw[8 + tl.off + 1] != 0x04:
        raise na.NativeError("TL is not the v0.25.0 200-byte byte1=0x04 form")
    if struct.unpack_from("<I", raw, 8 + tl.off + 0x48)[0] != 2:
        raise na.NativeError("TL count != 2")
    rows = [struct.unpack_from("<I", raw, 8 + tl.off + 0x4C + 4 * i)[0] for i in range(2)]
    if rows != OLD_ROWS: raise na.NativeError(f"unexpected TL rows {rows}")
    for r, h in zip(NEW_ROWS, EXPECT_CLASS15):
        eh, ek = m.ext[r]
        if eh != h or m.objects[m.by_hash[h]].cls != 15:
            raise na.NativeError(f"row {r} is not stock class-15 {h:#x}: {eh:#x}")
    for i, r in enumerate(NEW_ROWS):
        struct.pack_into("<I", raw, 8 + tl.off + 0x4C + 4 * i, r)
    after = na.Meta(bytes(raw), "v0.26.0")
    if after.ext != m.ext or after.ext_rel != m.ext_rel or after.index != m.index or after.tables != m.tables:
        raise na.NativeError("external tables changed")
    diffs = [i for i in range(len(raw)) if raw[i] != m.raw[i]]
    if len(diffs) != 6: raise na.NativeError(f"expected 6 changed bytes, got {len(diffs)}")
    path.write_bytes(bytes(raw))
    man_p = dst / "vicerpf-mod.json"; man = json.loads(man_p.read_text(encoding="utf-8"))
    man["version"] = "0.26.0"
    man["description"] = ("POSHLAYA MOLLY v0.26.0 (session 60, run 20): ONE variable - the two entry rows of our "
        "class-17 tracklist 0x0F1BFFD1 now point to stock Flash FM music class-15 rows 9437 (0x3FDE28E0, 213.991 s) "
        "and 9433 (0x7E1DE288, 151.590 s); everything else byte-identical to v0.25.0.")
    man_p.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    rep = {"schema": "build-v0260/1", "session": 60, "status": "v0.26.0 built: TL rows -> stock class-15; runtime NOT proven",
           "music_sha256": sha(bytes(raw)), "music_bytes": len(raw), "tl_hash": hex(TL_HASH),
           "old_rows": OLD_ROWS, "new_rows": NEW_ROWS, "stock_class15": [hex(h) for h in EXPECT_CLASS15],
           "changed_bytes": len(diffs), "src": str(src), "dst": str(dst)}
    Path(a.report).write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1)); return 0

if __name__ == "__main__":
    raise SystemExit(main())
