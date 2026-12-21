#!/usr/bin/env python3
"""Offline: append class-19 track metadata objects (RTT_/RTB_/RTDJ_) for our tracks.

Session 37 static RE (see ../evidence/playlist-population-re.json): the class-32 runtime track object
(vtable slot 22, RVA 0x11B0BD0) fills its metadata arrays from class-19 audio-config objects named
"<PREFIX>_%08X" % sound_hash, where sound_hash is joaat("<slug>_sound_<track id>"). The same track
markers are embedded in the AWC 0xBD block (trackid/beat/dj) by tools/make_awc.py.

Values written per track (must match the markers make_awc.py writes):
  RTT_<h>: count 1, entry {1, title_id}                    (title_id default 0x3EB placeholder)
  RTB_<h>: full 7-point stock cue grid scaled to duration (same ms/flags as make_awc.py beat markers)
  RTDJ_<h>: NOT created (no DJ banter on our station)

OFFLINE ONLY: reads a schema-86 music blob (base or already built by native_author) and writes a
candidate blob plus a report. It never touches game files, never installs a mod and never runs the game.

Usage:
  python author_track_meta.py --music <schema-86 music blob> --config ../konchelga.json \
      --durations-ms "id=ms,id=ms" --out-blob work/prep/music_common.bin --report work/prep/report.json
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
from make_awc import DEFAULT_TITLE_ID, MK_TRACKID, cue_grid  # noqa: E402

RTT_KEY_MIN = 0x3E9
RTT_KEY_MAX = 0x3AFE


def class19(entries: list[tuple[int, int]]) -> bytearray:
    data = bytearray(8 + 4 + 8 * len(entries))
    data[0] = 19
    data[1:5] = b"\xaa\xaa\xaa\xaa"
    struct.pack_into("<I", data, 8, len(entries))
    for i, (value, key) in enumerate(entries):
        struct.pack_into("<II", data, 12 + 8 * i, value & 0xFFFFFFFF, key & 0xFFFFFFFF)
    return data


def track_meta_entries(dur_ms: int, title_id: int) -> dict[str, list[tuple[int, int]]]:
    """RTT = {1, title_id}; RTB = full scaled cue grid (same ms/flags as make_awc.py beat markers);
    no RTDJ (our tracks have no DJ banter; 155 stock tracks also lack it)."""
    # Session 88: value 0 makes setup 0x11B0BD0 fall back to duration * float[+0x40]
    # and can leave a stale [obj+0x88] start offset inherited from a reused class-32
    # object (run 37: 155.8955 s / 101.5598 s while 2 PHONES had 0.0000).
    # A tiny positive value forces an explicit near-zero start: dVar18 > 0 and
    # duration > dVar18, so [obj+0x88] = 0.001 s instead of the inherited tail.
    rtt = [(1, title_id)]
    rtb = cue_grid(dur_ms)
    return {"RTT": rtt, "RTB": rtb}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--music", required=True, help="schema-86 music blob (base or built by native_author)")
    ap.add_argument("--config", required=True, help="konchelga.json")
    ap.add_argument("--out-blob", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--title-id", type=lambda s: int(s, 0), default=DEFAULT_TITLE_ID)
    ap.add_argument("--durations-ms", required=True, help="comma list id=ms for every track")
    a = ap.parse_args()

    base = na.Meta(Path(a.music).read_bytes(), a.music)
    if base.schema != na.SCHEMA_MUSIC:
        raise SystemExit(f"expected schema-86 music blob, got schema {base.schema}")
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    slug = cfg["station"]["slug"]
    # Session 66 rule: our display names (titles / sound names / label) are ALWAYS ASCII (latin).
    # The stock audio-config uses ASCII strings only; non-ASCII would be written as raw bytes into a
    # fixed 64-byte title field and shown garbled (or not at all) by the engine/UI.
    def _require_ascii(tag: str, value: str) -> None:
        if not isinstance(value, str) or not value or any(ord(ch) > 127 for ch in value):
            raise SystemExit(f"ASCII-only rule violated in {tag}: {value!r}")
    _require_ascii("station.label", cfg["station"].get("label", f"radio_{slug}"))
    for t in cfg["tracks"]:
        _require_ascii(f"track[{t.get('id')}].sound_name", t.get("sound_name"))
        for key in ("title_key", "artist_key"):
            if t.get(key):
                _require_ascii(f"track[{t.get('id')}].{key}", t[key])
    title_id = int(a.title_id)
    if not (RTT_KEY_MIN <= title_id <= RTT_KEY_MAX):
        raise SystemExit(f"title id 0x{title_id:x} outside observed stock range 0x{RTT_KEY_MIN:x}..0x{RTT_KEY_MAX:x}")
    durations = {}
    for part in filter(None, (s.strip() for s in a.durations_ms.split(","))):
        k, v = part.split("=")
        durations[k.strip()] = float(v)

    additions: list[na.NewObj] = []
    plan = []
    for t in cfg["tracks"]:
        tid = str(t["id"])
        sh = na.joaat(f"{slug}_sound_{tid}")
        dur = durations.get(tid)
        if dur is None:
            raise SystemExit(f"missing duration for {tid}; pass --durations-ms {tid}=<ms>")
        if dur <= 3000:
            raise SystemExit(f"duration {dur} ms too short for the cue grid")
        entries = track_meta_entries(dur, title_id)
        item: dict[str, Any] = {"id": tid, "sound_hash": f"0x{sh:08x}", "duration_ms": round(dur, 3), "objects": {}}
        for prefix, rows in entries.items():
            name = f"{prefix}_{sh:08X}"
            h = na.joaat(name)
            if h in base.by_hash:
                raise SystemExit(f"collision: {name} / 0x{h:08x} already exists in blob")
            obj = na.NewObj(name, h, class19(rows), [])
            additions.append(obj)
            item["objects"][prefix] = {"name": name, "hash": f"0x{h:08x}", "size": len(obj.data),
                                       "entries": [[v, f"0x{k:08x}"] for v, k in rows]}
        plan.append(item)

    # No external rows / relocations are added: class-19 objects are self-contained.
    na.build_music_objects.ext_rows = []  # type: ignore[attr-defined]
    na.build_music_objects.ext_rel = []  # type: ignore[attr-defined]
    result = na.append_objects(base, additions, music_tail=True, pad_before=16)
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
        "schema": "author-track-meta/2",
        "status": "offline; values mirror make_awc.py markers; title id is a placeholder",
        "base_blob": {"path": str(a.music), "sha256": na.sha256(Path(a.music).read_bytes()), "objects": len(base.objects)},
        "candidate_blob": {"path": str(out_blob), "sha256": na.sha256(result), "bytes": len(result), "objects": len(check.objects)},
        "added_objects": verified,
        "plan": plan,
        "markers_mirror": {
            "trackid": {"key": f"0x{MK_TRACKID:08x}", "value": title_id},
            "beat": "full stock good_4_u cue grid scaled to duration (same ms/flags as make_awc.py)",
            "dj": "not written (no RTDJ, no dj markers)",
        },
        "placeholders": {
            "title_id": f"0x{title_id:x} (unused in-range id; real semantics unresolved)",
            "cue grid": "stock good_4_u pattern (7 cues) scaled; flags 0x20/0x50/0x20/0x70/0x10/0x71/0x2 copied",
        },
        "pad_before": 16,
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
