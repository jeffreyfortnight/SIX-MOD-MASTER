#!/usr/bin/env python3
"""Offline prototype: append class-19 track metadata objects (RTT_/RTB_) for our tracks.

Session 37 static RE (see ../evidence/playlist-population-re.json): the class-32
runtime track object (vtable slot 22, RVA 0x11B0BD0) fills its metadata arrays from
class-19 audio-config objects named "<PREFIX>_%08X" % sound_hash, where sound_hash
is joaat("<slug>_sound_<track id>"). Our tracks have none of these objects, which
matches the empty arrays observed in run C.

This tool is OFFLINE ONLY: it reads the base schema-86 music blob and writes a
candidate blob plus a report. It never touches game files, never installs a mod
and never runs the game. Placeholder values (RTT key, RTB second field) are
explicit in the spec and marked as unresolved in the report.

Usage:
  python author_track_meta.py --music <base music blob> --config ../konchelga.json \
      --out-blob work/prep/music_common.bin --report work/prep/report.json \
      [--rtt-key 0x3EB]
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import native_author as na  # noqa: E402

RTT_KEY_MIN = 0x3E9
RTT_KEY_MAX = 0x3AFE
DEFAULT_RTT_KEY = 0x3EB  # unused in-range placeholder (see evidence)


def class19(entries: list[tuple[int, int]]) -> bytearray:
    data = bytearray(8 + 4 + 8 * len(entries))
    data[0] = 19
    data[1:5] = b"\xaa\xaa\xaa\xaa"
    struct.pack_into("<I", data, 8, len(entries))
    for i, (value, key) in enumerate(entries):
        struct.pack_into("<II", data, 12 + 8 * i, value & 0xFFFFFFFF, key & 0xFFFFFFFF)
    return data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--music", required=True, help="base schema-86 music_common blob")
    ap.add_argument("--config", required=True, help="konchelga.json")
    ap.add_argument("--out-blob", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--rtt-key", default=f"0x{DEFAULT_RTT_KEY:x}")
    ap.add_argument("--durations-ms", default="", help="optional comma list id=ms for RTB end time")
    a = ap.parse_args()

    base = na.Meta(Path(a.music).read_bytes(), a.music)
    if base.schema != na.SCHEMA_MUSIC:
        raise SystemExit(f"expected schema-86 music blob, got schema {base.schema}")
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    slug = cfg["station"]["slug"]
    rtt_key = int(a.rtt_key, 0)
    if not (RTT_KEY_MIN <= rtt_key <= RTT_KEY_MAX):
        raise SystemExit(f"RTT key 0x{rtt_key:x} outside observed stock range 0x{RTT_KEY_MIN:x}..0x{RTT_KEY_MAX:x}")
    durations = {}
    for part in filter(None, (s.strip() for s in a.durations_ms.split(","))):
        k, v = part.split("=")
        durations[k.strip()] = int(v)

    additions: list[na.NewObj] = []
    plan = []
    for t in cfg["tracks"]:
        tid = str(t["id"])
        sh = na.joaat(f"{slug}_sound_{tid}")
        rtt_name = f"RTT_{sh:08X}"
        rtb_name = f"RTB_{sh:08X}"
        for nm in (rtt_name, rtb_name):
            h = na.joaat(nm)
            if h in base.by_hash:
                raise SystemExit(f"collision: {nm} / 0x{h:08x} already exists in base")
        dur = durations.get(tid)
        if dur is None:
            # AWC duration is not read here; caller may pass --durations-ms.
            raise SystemExit(f"missing duration for {tid}; pass --durations-ms {tid}=<ms>")
        if dur <= 2000:
            raise SystemExit(f"duration {dur} ms too short for stock-shaped RTB")
        rtt = na.NewObj(rtt_name, na.joaat(rtt_name), class19([(0, rtt_key)]), [])
        rtb = na.NewObj(rtb_name, na.joaat(rtb_name), class19([(1000, 0x220), (dur - 1000, 0x2)]), [])
        additions.extend([rtt, rtb])
        plan.append({
            "id": tid, "sound_hash": f"0x{sh:08x}", "duration_ms": dur,
            "RTT": {"name": rtt_name, "hash": f"0x{rtt.hash:08x}", "entries": [[0, f"0x{rtt_key:04x}"]]},
            "RTB": {"name": rtb_name, "hash": f"0x{rtb.hash:08x}", "entries": [[1000, "0x220"], [dur - 1000, "0x2"]]},
        })

    # No external rows / relocations are added: class-19 objects are self-contained.
    na.build_music_objects.ext_rows = []  # type: ignore[attr-defined]
    na.build_music_objects.ext_rel = []  # type: ignore[attr-defined]
    result = na.append_objects(base, additions, music_tail=True)
    check = na.Meta(result, "candidate")
    if len(check.objects) != len(base.objects) + len(additions):
        raise SystemExit("read-back object count mismatch")
    for old in base.objects:
        if check.data[old.off:old.off + old.size] != base.obj_bytes(old):
            raise SystemExit(f"base object 0x{old.hash:08x} changed in candidate")
    if check.ext != base.ext or check.ext_rel != base.ext_rel:
        raise SystemExit("external tables changed unexpectedly")
    verified = []
    for nm in additions:
        o = check.objects[check.by_hash[nm.hash]]
        if check.obj_bytes(o) != bytes(nm.data):
            raise SystemExit(f"read-back bytes differ for {nm.name}")
        verified.append({"name": nm.name, "hash": f"0x{nm.hash:08x}", "size": o.size, "class": o.cls})
    out_blob = Path(a.out_blob)
    out_blob.parent.mkdir(parents=True, exist_ok=True)
    out_blob.write_bytes(result)
    report = {
        "schema": "author-track-meta/1",
        "status": "offline prototype; NOT installed; placeholder values pending semantics",
        "base_blob": {"path": str(a.music), "sha256": na.sha256(Path(a.music).read_bytes()), "objects": len(base.objects)},
        "candidate_blob": {"path": str(out_blob), "sha256": na.sha256(result), "bytes": len(result), "objects": len(check.objects)},
        "added_objects": verified,
        "plan": plan,
        "placeholders": {
            "RTT_key": f"0x{rtt_key:04x} (unused in-range id; real semantics unresolved)",
            "RTB_second_field": "0x220 / 0x2 copied from stock count-2 shape; semantics unresolved",
            "RTDJ": "omitted (optional; our station has no DJ banter)"
        },
        "readback": "PASS (base objects unchanged, external tables unchanged, added objects byte-identical)",
    }
    rep = Path(a.report)
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("added:", [(v["name"], v["hash"], v["size"]) for v in verified])
    print("candidate sha256:", report["candidate_blob"]["sha256"], "bytes", len(result))
    print("wrote", out_blob, "and", rep)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
