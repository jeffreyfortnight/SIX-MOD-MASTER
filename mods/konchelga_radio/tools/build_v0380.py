#!/usr/bin/env python3
"""Build v0.38.0: one variable — RTT_ start-offset value 0 -> 1 for our two tracks.

Session 88, run 37 analysis: the class-32 setup path 0x11B0BD0 reads
`dVar18 = *(double *)(class15_runtime + 0x38)`; if it is <= 0 it falls back to
`duration * float[+0x40]`, and if duration <= dVar18 it does NOT write [obj+0x88].
In run 37 our entry 0 had inherited/nonzero `f88=[obj+0x88]` (155.8955 s on the
first setup, 101.5598 s on the second) while 2 PHONES had 0.0000 s. The RTT_
object for each of our tracks is looked up by `RTT_%08X` of joaat(slug_sound_id),
and its single entry value is currently 0. Setting it to 1 (>0, far below
duration) makes setup explicitly write ~0.001 s instead of inheriting a stale
start offset.

Nothing else changes: sounds resource (including v0.37.0 table1/codec), AWC,
containers, durations, cue grid, sref and relocation arrays stay byte-identical.

Usage:
  python build_v0380.py [--src work/session87/staging-v0.37.0]
                        [--dst work/session88/staging-v0.38.0]
                        [--report evidence/build-v0380.json]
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
SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
MAN = "vicerpf-mod.json"
SRC_VERSION = "0.37.0"
SRC_MUSIC_SHA = "d45119c4"  # v0.37.0 music resource prefix
RTT_VALUE_BEFORE = 0
RTT_VALUE_AFTER = 1
TITLE_ID = 0x3EB
SLUG = "konchelga_fm"
TRACK_IDS = ("budu_tvoim_pesikom", "rayskiye_tsvety")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def rtt_hashes() -> list[int]:
    out = []
    for tid in TRACK_IDS:
        sh = na.joaat(f"{SLUG}_sound_{tid}")
        out.append(na.joaat("RTT_%08X" % sh))
    return out


def patch_music(raw: bytes) -> tuple[bytes, dict]:
    m = na.Meta(raw, "v0.37.0-music")
    if m.schema != na.SCHEMA_MUSIC:
        raise na.NativeError("music resource is not schema-86")
    out = bytearray(raw)
    changed = []
    for h in rtt_hashes():
        if h not in m.by_hash:
            raise na.NativeError(f"RTT_ object 0x{h:08x} absent")
        o = m.objects[m.by_hash[h]]
        if o.cls != 19 or o.size != 20:
            raise na.NativeError(f"RTT_ object 0x{h:08x} shape {o.cls}/{o.size}")
        at = 8 + o.off + 12  # entry[0].value after [u8 cls][u8..][u32 count]
        count, value, title = struct.unpack_from("<III", raw, 8 + o.off + 8)
        if (count, value, title) != (1, RTT_VALUE_BEFORE, TITLE_ID):
            raise na.NativeError(f"RTT_ 0x{h:08x} is not {{1,0,0x3eb}}: {count}/{value}/{title:#x}")
        struct.pack_into("<I", out, at, RTT_VALUE_AFTER)
        changed.append(at)
    info = dict(rtt_objects=[f"0x{h:08x}" for h in rtt_hashes()], value_before=RTT_VALUE_BEFORE,
                value_after=RTT_VALUE_AFTER, title_id=f"0x{TITLE_ID:08x}", patch_offsets=changed)
    return bytes(out), info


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


def build(src: Path, dst: Path) -> dict:
    src, dst = src.resolve(), dst.resolve()
    if dst.exists():
        raise na.NativeError(f"output already exists: {dst}")
    if WORK not in dst.parents:
        raise na.NativeError("output must be under work/")
    raw_music = (src / MUSIC).read_bytes()
    raw_sounds = (src / SOUNDS).read_bytes()
    if not sha(raw_music).startswith(SRC_MUSIC_SHA):
        raise na.NativeError("music resource is not the v0.37.0 file")
    manifest = json.loads((src / MAN).read_text(encoding="utf-8-sig"))
    if manifest.get("version") != SRC_VERSION:
        raise na.NativeError(f"manifest version {manifest.get('version')} != {SRC_VERSION}")
    out, info = patch_music(raw_music)
    if len(out) != len(raw_music):
        raise na.NativeError("music size changed")
    diff = [i for i in range(len(raw_music)) if raw_music[i] != out[i]]
    if len(diff) != len(info["patch_offsets"]) or sorted(diff) != sorted(info["patch_offsets"]):
        raise na.NativeError(f"unexpected music diff {diff[:20]}")
    after = na.Meta(out, "v0.38.0-music")
    before = na.Meta(raw_music, "v0.37.0-music")
    if (after.schema, after.data_len, after.index_at) != (before.schema, before.data_len, before.index_at):
        raise na.NativeError("music header changed")
    if after.index != before.index or after.tail != before.tail:
        raise na.NativeError("music index/tail changed")
    if [(o.hash, o.off, o.size, o.cls) for o in after.objects] != [
            (o.hash, o.off, o.size, o.cls) for o in before.objects]:
        raise na.NativeError("music objects changed")
    for h in rtt_hashes():
        b = after.obj_bytes(after.objects[after.by_hash[h]])
        if struct.unpack_from("<III", b, 8) != (1, 1, TITLE_ID):
            raise na.NativeError("RTT_ read-back failed")

    before_tree = tree(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        stage = Path(tmp) / "copy"
        shutil.copytree(src, stage)
        (stage / MUSIC).write_bytes(out)
        manifest["version"] = "0.38.0"
        manifest["description"] = (
            "POSHLAYA MOLLY / session 88 / run 38: v0.37.0 + RTT_ entry value 0 -> 1 for our two "
            "tracks, so class-32 setup writes a near-zero [obj+0x88] start offset instead of "
            "inheriting a stale tail. Sounds/table1/codec/AWC/durations unchanged. Not a release.")
        (stage / MAN).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        after_tree = tree(stage)
        changed = sorted(k for k in after_tree if before_tree.get(k) != after_tree[k])
        if changed != sorted([MUSIC, MAN]):
            raise na.NativeError(f"unexpected changed set {changed}")
        if any(k not in after_tree for k in before_tree):
            raise na.NativeError("a source file is missing")
        if (after_tree[SOUNDS] != before_tree[SOUNDS]):
            raise na.NativeError("sounds resource changed")
        stage.rename(dst)
    info.update(status="STAGED_ONLY", src=str(src), dst=str(dst), changed=changed,
                files=len(after_tree), readback="PASS",
                sounds_sha256=sha(raw_sounds), music_sha256_before=sha(raw_music),
                music_sha256_after=sha(out), tree_readback="PASS",
                one_variable="RTT_ entry value 0 -> 1 (near-zero start offset)")
    return info


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=WORK / "session87/staging-v0.37.0")
    ap.add_argument("--dst", type=Path, default=WORK / "session88/staging-v0.38.0")
    ap.add_argument("--report", type=Path, default=MOD / "evidence/build-v0380.json")
    a = ap.parse_args()
    info = build(a.src, a.dst)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: info[k] for k in ("status", "readback", "one_variable", "rtt_objects",
                                           "music_sha256_after")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
