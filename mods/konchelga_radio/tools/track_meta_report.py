#!/usr/bin/env python3
"""Read-only report: per-track class-19 metadata objects (RTT_/RTB_/RTMCI_/RTA_/RTDJ_).

Session 37 static RE (see ../evidence/playlist-population-re.json):
class-32 vtable slot 22 (RVA 0x11B0BD0) fills the runtime track arrays from
class-19 audio-config objects looked up by joaat("<PREFIX>_%08X" % sound_hash),
where sound_hash is the hash of the class-15 track's +0x0C external row
(joaat(sound_name)). It never reads the class-17 tracklist or radioschedule.zmt.

This tool only reads: the base schema-86 music blob, the base schema-166 sounds
blob and konchelga.json. It writes a JSON report and never modifies game data.

Usage:
  python track_meta_report.py --music <music_common blob> --sounds <sounds_common blob> \
      --config ../konchelga.json --out ../evidence/track-meta-report.json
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

PREFIXES = ("RTT_", "RTB_", "RTMCI_", "RTA_", "RTDJ_")
RTDJ_KEYS = {
    0x449687BA: "field_0x374",
    0x2CC6E05E: "field_0x378",
    0x7DCE9FA0: "field_0x37C",
    0x71D8DCAD: "field_0x380",
}


def find(metas: dict[str, na.Meta], h: int) -> tuple[str, na.Meta, na.Obj] | None:
    for name, meta in metas.items():
        i = meta.by_hash.get(h)
        if i is not None:
            return name, meta, meta.objects[i]
    return None


def dump_class19(meta: na.Meta, obj: na.Obj) -> dict[str, Any]:
    b = meta.obj_bytes(obj)
    out: dict[str, Any] = {"hash": f"0x{obj.hash:08x}", "class": obj.cls, "size": obj.size}
    if obj.cls != 19 or len(b) < 12:
        out["raw"] = b[:32].hex()
        return out
    count = struct.unpack_from("<I", b, 8)[0]
    entries = []
    for i in range(count):
        off = 12 + 8 * i
        if off + 8 > len(b):
            out["truncated_at"] = i
            break
        v, k = struct.unpack_from("<II", b, off)
        entries.append({"value": v, "key": k, "key_hex": f"0x{k:08x}"})
    out["count"] = count
    out["entries"] = entries
    return out


def track_meta(metas: dict[str, na.Meta], sound_hash: int) -> dict[str, Any]:
    res: dict[str, Any] = {"sound_hash": f"0x{sound_hash:08x}", "objects": {}}
    for pre in PREFIXES:
        name = f"{pre}{sound_hash:08X}"
        h = na.joaat(name)
        found = find(metas, h)
        if found is None:
            res["objects"][pre.rstrip("_")] = {"name": name, "hash": f"0x{h:08x}", "present": False}
            continue
        store, meta, obj = found
        item = dump_class19(meta, obj)
        item.update({"name": name, "present": True, "store": store})
        res["objects"][pre.rstrip("_")] = item
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--music", required=True)
    ap.add_argument("--sounds", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    metas = {
        "music": na.Meta(Path(a.music).read_bytes(), a.music),
        "sounds": na.Meta(Path(a.sounds).read_bytes(), a.sounds),
    }
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    station = cfg["station"]
    slug = station["slug"]
    music = metas["music"]
    # Base coverage across all schema-86 class-15 tracks.
    coverage = {pre.rstrip("_"): 0 for pre in PREFIXES}
    class15 = 0
    for o in music.objects:
        if o.cls != 15:
            continue
        b = music.obj_bytes(o)
        if len(b) < 20:
            continue
        e1 = struct.unpack_from("<I", b, 0x0C)[0]
        if e1 >= len(music.ext):
            continue
        class15 += 1
        sh = music.ext[e1][0]
        for pre in PREFIXES:
            if na.joaat(f"{pre}{sh:08X}") in music.by_hash or na.joaat(f"{pre}{sh:08X}") in metas["sounds"].by_hash:
                coverage[pre.rstrip("_")] += 1
    report: dict[str, Any] = {
        "schema": "track-meta-report/1",
        "session": 37,
        "status": "offline read-only; static RE finding, not verified by a game run",
        "writer": "class-32 vtable slot 22, RVA 0x11B0BD0 (see evidence/playlist-population-re.json)",
        "base": {
            "music_objects": len(music.objects),
            "class15_tracks": class15,
            "class19_objects": sum(1 for o in music.objects if o.cls == 19),
            "tracks_with_prefix": coverage,
        },
        "station": {"slug": slug, "pack": station.get("pack"), "tracks": []},
    }
    for t in cfg["tracks"]:
        sound_name = f"{slug}_sound_{t['id']}"
        sh = na.joaat(sound_name)
        item = {"id": t["id"], "sound_name": sound_name}
        item.update(track_meta(metas, sh))
        report["station"]["tracks"].append(item)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for t in report["station"]["tracks"]:
        present = [k for k, v in t["objects"].items() if v["present"]]
        print(f"{t['id']}: sound_hash={t['sound_hash']} present={present or 'NONE'}")
    print("base coverage:", coverage, "of", class15, "class-15 tracks")
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
