#!/usr/bin/env python3
"""Build v0.40.0: one variable -- BankSizes size/loaded row synced with the rebuilt AWC.

Run 40: the installed AWC is the NEW one (budu 4325856 B, sha 0398e53e...fe9481),
but the BankSizes row for our key still reads size=loaded=4325680. The engine reads
only that many bytes of the bank, so the 176 new marker bytes are never parsed and
our deck has sect_count=0. v0.40.0 changes ONLY the two u32 in that row:

  key 0x4309e344: size 4325680 -> 4325856, loaded 4325680 -> 4325856

header/group/flag are untouched; codec, container, name, table1, music, duration,
RTT=1 and the AWC bytes are untouched. The second key named in the TЗ (0x5ad782c9,
rayskiye) has NO row in the metadata and is therefore skipped, as the TЗ allows
("если строка присутствует"). No new row is invented.

NOTE ON PATH: the TЗ names sounds_common (eea904bacae41bbe) as the BankSizes carrier,
but that resource is schema 166 and contains no such key. The actual BankSizes table
(schema 26, object 0xdb84788c at 0x2a878) lives in
audio.rpf/core.metadata.rpf/85428c98e5b4a8a6; the row is patched there, by fact.

Usage:
  python build_v0400.py [--src work/session90/staging-v0.39.0]
                        [--dst work/session92/staging-v0.40.0]
                        [--report evidence/run41/build-v0.40.0.json]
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
BANK = "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"
SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
AWC_BUDU = "audio.rpf/sfx/core.radiostation.flash_fm.rpf/budu_tvoim_pesikom.awc"
AWC_RAY = "audio.rpf/sfx/core.radiostation.konchelga_fm.rpf/rayskiye_tsvety.awc"
MAN = "vicerpf-mod.json"
SRC_VERSION = "0.39.0"
SRC_BANK_SHA = "f994719eb3532add"
KEY = 0x4309E344
OLD_SIZE = 4325680
NEW_SIZE = 4325856
ROW_BEFORE = (KEY, OLD_SIZE, OLD_SIZE, 2048, 0x2DF83B87, 2)
ROW_AFTER = (KEY, NEW_SIZE, NEW_SIZE, 2048, 0x2DF83B87, 2)
RAYSKIYE_KEY = 0x5AD782C9
RAYSKIYE_SIZE = 2879952
AWC_SHA = {
    AWC_BUDU: "0398e53e55974f12ced8eff5e5ed55e4ac883dae4dd3270985da241d31fe9481",
    AWC_RAY: "a6fec84eadd61935a76a9a0d9afd8a0acb713195d008e5c73dcacd7ad5b723cf",
}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def find_rows(raw: bytes, key: int) -> list[tuple[int, tuple[int, ...]]]:
    out = []
    for off in range(0, len(raw) - 24, 4):
        if struct.unpack_from("<I", raw, off)[0] == key:
            out.append((off, struct.unpack_from("<6I", raw, off)))
    return out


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


def patch_bank(raw: bytes) -> tuple[bytes, dict]:
    rows = find_rows(raw, KEY)
    if len(rows) != 1:
        raise na.NativeError(f"expected one BankSizes row for 0x{KEY:08x}, got {len(rows)}")
    at, row = rows[0]
    if row != ROW_BEFORE:
        raise na.NativeError(f"BankSizes row mismatch: {row} != {ROW_BEFORE}")
    out = bytearray(raw)
    struct.pack_into("<II", out, at + 4, NEW_SIZE, NEW_SIZE)
    readback = find_rows(bytes(out), KEY)
    if readback != [(at, ROW_AFTER)]:
        raise na.NativeError(f"BankSizes read-back failed: {readback}")
    # Everything else byte-identical.
    diff = [i for i in range(len(raw)) if raw[i] != out[i]]
    if not diff or any(not (at + 4 <= i < at + 12) for i in diff):
        raise na.NativeError(f"unexpected BankSizes diff {diff[:20]}")
    before, after = na.Meta(raw, "v0.39.0-bank"), na.Meta(bytes(out), "v0.40.0-bank")
    if (before.schema, before.index, before.tail) != (after.schema, after.index, after.tail):
        raise na.NativeError("BankSizes header/index/tail changed")
    if [(o.hash, o.off, o.size, o.cls) for o in before.objects] != [
            (o.hash, o.off, o.size, o.cls) for o in after.objects]:
        raise na.NativeError("BankSizes objects changed")
    if 0xDB84788C not in after.by_hash or after.objects[after.by_hash[0xDB84788C]].off != 0x2A878:
        raise na.NativeError("BankSizes object 0xdb84788c missing")
    return bytes(out), dict(offset=at, row_before=["0x%08x" % x for x in ROW_BEFORE],
                            row_after=["0x%08x" % x for x in ROW_AFTER],
                            diff_offsets=diff, schema=after.schema,
                            object="0xdb84788c", object_offset="0x2a878")


def build(src: Path, dst: Path) -> dict:
    src, dst = src.resolve(), dst.resolve()
    if dst.exists():
        raise na.NativeError(f"output already exists: {dst}")
    if WORK not in dst.parents:
        raise na.NativeError("output must be under work/")
    raw_bank = (src / BANK).read_bytes()
    if not sha(raw_bank).startswith(SRC_BANK_SHA):
        raise na.NativeError("BankSizes resource is not the v0.39.0 file")
    raw_sounds = (src / SOUNDS).read_bytes()
    raw_music = (src / MUSIC).read_bytes()
    manifest = json.loads((src / MAN).read_text(encoding="utf-8-sig"))
    if manifest.get("version") != SRC_VERSION:
        raise na.NativeError(f"manifest version {manifest.get('version')} != {SRC_VERSION}")
    # AWC bytes in the source staging must already be the rebuilt ones.
    for rel, expect in AWC_SHA.items():
        got = sha((src / rel).read_bytes())
        if got != expect:
            raise na.NativeError(f"{rel} sha {got} != {expect}")
    bank, info = patch_bank(raw_bank)
    ray_rows = find_rows(raw_bank, RAYSKIYE_KEY)
    if ray_rows:
        raise na.NativeError("rayskiye row appeared unexpectedly; TЗ case 'if present' changed")

    before_tree = tree(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        stage = Path(tmp) / "copy"
        shutil.copytree(src, stage)
        (stage / BANK).write_bytes(bank)
        manifest["version"] = "0.40.0"
        manifest["description"] = (
            "POSHLAYA MOLLY / session 92 / run 41: v0.39.0 + BankSizes size/loaded 4325680 -> "
            "4325856 for key 0x4309e344, matching the rebuilt budu AWC with section markers. "
            "Codec/container/name/table1/music/duration/RTT=1/AWC bytes unchanged.")
        (stage / MAN).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        after_tree = tree(stage)
        changed = sorted(k for k in after_tree if before_tree.get(k) != after_tree[k])
        if changed != sorted([BANK, MAN]):
            raise na.NativeError(f"unexpected changed set {changed}")
        if any(k not in after_tree for k in before_tree):
            raise na.NativeError("a source file is missing")
        if after_tree[SOUNDS] != before_tree[SOUNDS] or after_tree[MUSIC] != before_tree[MUSIC]:
            raise na.NativeError("sounds/music resource changed")
        stage.rename(dst)

    info.update(status="STAGED_ONLY", src=str(src), dst=str(dst), changed=changed,
                files=len(after_tree), readback="PASS", tree_readback="PASS",
                one_variable="BankSizes {size,loaded} 4325680 -> 4325856 for 0x4309e344",
                bank_sha256_before=sha(raw_bank), bank_sha256_after=sha(bank),
                sounds_sha256=sha(raw_sounds), music_sha256=sha(raw_music),
                awc_sha256=AWC_SHA,
                skipped_keys={
                    "0x5ad782c9": "absent from BankSizes metadata; no row to update (no row invented)",
                },
                note="BankSizes carrier is 85428c98e5b4a8a6 (schema 26, obj 0xdb84788c); "
                     "sounds_common eea904bacae41bbe is schema 166 and has no such row")
    return info


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=WORK / "session90/staging-v0.39.0")
    ap.add_argument("--dst", type=Path, default=WORK / "session92/staging-v0.40.0")
    ap.add_argument("--report", type=Path, default=MOD / "evidence/run41/build-v0.40.0.json")
    a = ap.parse_args()
    info = build(a.src, a.dst)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: info[k] for k in ("status", "readback", "one_variable", "changed",
                                           "bank_sha256_after", "skipped_keys")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
