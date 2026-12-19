#!/usr/bin/env python3
"""v0.28.0 = v0.27.0 with ONE change: in BOTH our class-12 title objects (0x7D90A808, 0x3AB8B6E1)
bytes +0x50..+0x5F = FF x16 (invalid-ref sentinel, as stock 0x927DA905). 32 bytes total."""
from __future__ import annotations
import argparse, hashlib, json, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; MOD = HERE.parent; REPO = MOD.parents[1]
sys.path.insert(0, str(HERE)); import native_author as na
MUSIC_ENTRY = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
OBJS = [0x7D90A808, 0x3AB8B6E1]
def sha(b): return hashlib.sha256(b).hexdigest()
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(REPO / "work/konchelga-native/staging-v0.27.0"))
    ap.add_argument("--dst", default=str(REPO / "work/konchelga-native/staging-v0.28.0"))
    ap.add_argument("--report", default=str(MOD / "evidence/build-v0280.json"))
    a = ap.parse_args(); src, dst = Path(a.src), Path(a.dst)
    if dst.exists(): shutil.rmtree(dst)
    shutil.copytree(src, dst)
    mp = dst / MUSIC_ENTRY; raw = bytearray(mp.read_bytes())
    m = na.Meta(bytes(raw), "v0.27.0")
    for h in OBJS:
        o = m.objects[m.by_hash[h]]
        if o.cls != 12 or o.size != 108: raise na.NativeError(f"{h:#x}: not class-12 108B")
        off = 8 + o.off
        if raw[off+0x50:off+0x60] != b"\x00" * 16: raise na.NativeError(f"{h:#x}: sentinel not zeros")
        raw[off+0x50:off+0x60] = b"\xff" * 16
    after = na.Meta(bytes(raw), "v0.28.0")
    if after.ext != m.ext or after.ext_rel != m.ext_rel or after.index != m.index or after.tables != m.tables:
        raise na.NativeError("external tables changed")
    diffs = sum(1 for i in range(len(raw)) if raw[i] != m.raw[i])
    if diffs != 32: raise na.NativeError(f"expected 32 changed bytes, got {diffs}")
    mp.write_bytes(bytes(raw))
    man_p = dst / "vicerpf-mod.json"; man = json.loads(man_p.read_text(encoding="utf-8"))
    man["version"] = "0.28.0"
    man["description"] = ("POSHLAYA MOLLY v0.28.0 (session 64, run 22): ONE change - both our class-12 title objects "
        "(0x7D90A808, 0x3AB8B6E1) bytes +0x50..+0x5F = FF x16 (invalid-ref sentinel like stock 0x927DA905). "
        "Everything else byte-identical to v0.27.0 (entry0 = our chain -> stock good_4_u bank; entry1 = stock row 9437).")
    man_p.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    rep = {"schema": "build-v0280/1", "session": 64, "status": "v0.28.0 built: class-12 sentinel 00x16 -> FFx16 (2 objects)",
           "music_sha256": sha(bytes(raw)), "music_bytes": len(raw), "changed_bytes": diffs, "objects": [hex(h) for h in OBJS], "dst": str(dst)}
    Path(a.report).write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1)); return 0
if __name__ == "__main__":
    raise SystemExit(main())
