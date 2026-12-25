#!/usr/bin/env python3
"""Build v0.41.0: A1 data lever -- both owner AWCs rebuilt from Opus CBR 128k/20 ms.

Run 54 (D65) confirmed the A1 stop: pump FUN_144e641f0 stops at FUN_144e64710, which
passes only when local_34 == 1 and bytes-2 < 0x281, i.e. the Opus packet length must
be <= 640 B (XApu slot 0x280 in FUN_144f20ad0). The v0.40.0 AWCs were VBR: budu had
310/9818 packets > 640 B (max 796), rayskiye 12/6926 (max 776); stock good_4_u.awc is
CBR (8451 x 320 B + 31 x 3 B).

v0.41.0 changes ONLY the audio data of the two owner tracks and the BankSizes size for
our key; headers, cid, ns, markers, duration, codec, station metadata, table1, sounds,
music and code are untouched:

  budu_tvoim_pesikom.awc   4325856 -> 3379664 B  (9818 packets, every one 320 B)
  rayskiye_tsvety.awc      2879952 -> 2384336 B  (6926 packets, every one 320 B)
  BankSizes 0x4309e344:    size/loaded 4325856 -> 3379664
  rayskiye key 0x5ad782c9: no BankSizes row (absent; no row invented)

Both Opus streams are CBR 128 kbps, 20 ms frames, -application audio (pre_skip 312,
48 kHz stereo), same sample counts as v0.40.0 (9424348 / 6648608), so ns and the 21
default markers are byte-identical. Defect proof: evidence/AWC_DEFECT.md.

Usage:
  python build_v0410.py --src <local-staging-v0.40.0>
                        [--dst work/build/staging-v0.41.0]
                        [--report work/build/build-v0.41.0-report.json]
Note: historical builder and shared helper module (imported by editor_build.py).
Needs local AWC assets (mods/konchelga_radio/assets/audio is not in git).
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
import make_awc as ma
import native_author as na

WORK = REPO / "work"
BANK = "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"
SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
AWC_BUDU = "audio.rpf/sfx/core.radiostation.flash_fm.rpf/budu_tvoim_pesikom.awc"
AWC_RAY = "audio.rpf/sfx/core.radiostation.konchelga_fm.rpf/rayskiye_tsvety.awc"
MAN = "vicerpf-mod.json"
SRC_VERSION = "0.40.0"
SRC_BANK_SHA = "41d70fc4554e6a0ef8f1ed245db19bbcf4968b62294df771bd2e79bf1fd0ea5d"
KEY = 0x4309E344
OLD_SIZE = 4325856
NEW_SIZE = 3379664
ROW_BEFORE = (KEY, OLD_SIZE, OLD_SIZE, 2048, 0x2DF83B87, 2)
ROW_AFTER = (KEY, NEW_SIZE, NEW_SIZE, 2048, 0x2DF83B87, 2)
RAYSKIYE_KEY = 0x5AD782C9
OLD_AWC_SHA = {
    AWC_BUDU: "0398e53e55974f12ced8eff5e5ed55e4ac883dae4dd3270985da241d31fe9481",
    AWC_RAY: "a6fec84eadd61935a76a9a0d9afd8a0acb713195d008e5c73dcacd7ad5b723cf",
}
AWC_SHA = {
    AWC_BUDU: "965e0d9329fc7c9d08e6e7bbedc5d735e63957fa0e4e2a71e694a882b792161a",
    AWC_RAY: "a4c9e447f7889f795c9dbaf0552beeb8be83213c8fda70f23e450dccbd92751e",
}
AWC_BYTES = {
    AWC_BUDU: 3379664,
    AWC_RAY: 2384336,
}
AWC_SRC = {
    AWC_BUDU: MOD / "assets/audio/budu_tvoim_pesikom.awc",
    AWC_RAY: MOD / "assets/audio/rayskiye_tsvety.awc",
}
GATE_LIMIT = 640  # FUN_144e64710: bytes-2 < 0x281  <=>  packet length <= 0x280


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


def gate_stats(lens: list[int], firsts: list[int]) -> dict:
    """FUN_144e64710 criterion: every packet length <= 640 (bytes-2 < 0x281)."""
    if not lens or not firsts:
        raise na.NativeError("empty packet list")
    return {
        "packets": len(lens), "min": min(lens), "max": max(lens),
        "over_gate": sum(1 for x in lens if x > GATE_LIMIT),
        "unique": len(set(lens)),
        "pages_first_over_gate": sum(1 for x in firsts if x > GATE_LIMIT),
        "pages_first_max": max(firsts),
    }


def scan_packets(raw: bytes) -> dict:
    """Walk every page of an AWC written by make_awc and measure u16 packet lengths.

    Independent of the Opus source: this is what the engine's pump will read
    through FUN_144e64480 (u16 at block+0x10, then the next u16 per packet).
    """
    p = ma.parse_back(raw)
    off, size, bs, page = p["data_off"], p["data_size"], p["block_size"], ma.PAGE
    end = off + size
    if end > len(raw):
        raise na.NativeError("AWC data section beyond EOF")
    lens: list[int] = []
    firsts: list[int] = []
    pages = 0
    for b in range(p["blocks"]):
        base0 = off + b * bs
        magic, npages, z0, _units, z2, z3 = struct.unpack_from("<6I", raw, base0)
        if magic != 0xFFFFFFFF or (z0, z2, z3) != (0, 0, 0):
            raise na.NativeError(f"block {b}: bad header")
        dir_bytes = ((24 + 4 * npages + page - 1) // page) * page
        pages_at = base0 + dir_bytes
        next_base = base0 + bs if b < p["blocks"] - 1 else end
        if pages_at + npages * page > next_base:
            raise na.NativeError(f"block {b}: pages overlap next block")
        if b < p["blocks"] - 1 and any(raw[pages_at + npages * page:next_base]):
            raise na.NativeError(f"block {b}: non-zero pad")
        for pg in range(npages):
            base = pages_at + pg * page
            q = 0
            first = True
            while q + 2 <= page:
                ln = struct.unpack_from("<H", raw, base + q)[0]
                if ln == 0:
                    break
                if q + 2 + ln > page:
                    raise na.NativeError(f"block {b} page {pg}: packet overruns page")
                if first:
                    firsts.append(ln)
                    first = False
                lens.append(ln)
                q += 2 + ln
            if any(raw[base + q:base + page]):
                raise na.NativeError(f"block {b} page {pg}: non-zero tail")
            pages += 1
        if b == p["blocks"] - 1 and pages_at + npages * page != end:
            raise na.NativeError("last block does not end at data_size")
    out = gate_stats(lens, firsts)
    out.update(pages=pages, ns=p["ns"], cid=p["cid"], blocks=p["blocks"],
               data_size=p["data_size"], markers=p["markers"])
    return out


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
    diff = [i for i in range(len(raw)) if raw[i] != out[i]]
    if not diff or any(not (at + 4 <= i < at + 12) for i in diff):
        raise na.NativeError(f"unexpected BankSizes diff {diff[:20]}")
    before, after = na.Meta(raw, "v0.40.0-bank"), na.Meta(bytes(out), "v0.41.0-bank")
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
    if sha(raw_bank) != SRC_BANK_SHA:
        raise na.NativeError("BankSizes resource is not the v0.40.0 file")
    raw_sounds = (src / SOUNDS).read_bytes()
    raw_music = (src / MUSIC).read_bytes()
    manifest = json.loads((src / MAN).read_text(encoding="utf-8-sig"))
    if manifest.get("version") != SRC_VERSION:
        raise na.NativeError(f"manifest version {manifest.get('version')} != {SRC_VERSION}")
    # Source staging must still carry the v0.40.0 VBR AWCs.
    for rel, expect in OLD_AWC_SHA.items():
        got = sha((src / rel).read_bytes())
        if got != expect:
            raise na.NativeError(f"source {rel} sha {got} != {expect}")
    # New CBR AWCs: pinned by sha and by the packet gate.
    new_awcs: dict[str, bytes] = {}
    awc_packets: dict[str, dict] = {}
    for rel, asset in AWC_SRC.items():
        raw = asset.read_bytes()
        if sha(raw) != AWC_SHA[rel]:
            raise na.NativeError(f"asset {asset.name} sha {sha(raw)} != {AWC_SHA[rel]}")
        if len(raw) != AWC_BYTES[rel]:
            raise na.NativeError(f"asset {asset.name} is {len(raw)} B, expected {AWC_BYTES[rel]}")
        info = scan_packets(raw)
        if info["max"] > GATE_LIMIT or info["over_gate"] != 0:
            raise na.NativeError(f"asset {asset.name}: packet gate violated: {info}")
        if info["pages_first_over_gate"] != 0:
            raise na.NativeError(f"asset {asset.name}: page starts over gate: {info}")
        new_awcs[rel] = raw
        awc_packets[rel] = {k: info[k] for k in ("packets", "min", "max", "over_gate", "unique",
                                                 "pages", "pages_first_over_gate", "pages_first_max",
                                                 "blocks", "ns", "cid")}
    bank, info = patch_bank(raw_bank)
    ray_rows = find_rows(raw_bank, RAYSKIYE_KEY)
    if ray_rows:
        raise na.NativeError("rayskiye row appeared unexpectedly; case 'if present' changed")

    before_tree = tree(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        stage = Path(tmp) / "copy"
        shutil.copytree(src, stage)
        (stage / BANK).write_bytes(bank)
        for rel, raw in new_awcs.items():
            (stage / rel).write_bytes(raw)
        manifest["version"] = "0.41.0"
        manifest["description"] = (
            "POSHLAYA MOLLY / session 108 / run 55: v0.40.0 + A1 data fix (AWC_DEFECT.md). "
            "Both owner AWCs rebuilt from Opus CBR 128k/20 ms (320 B packets, pre_skip 312; "
            "max packet 320 <= 640 gate FUN_144e64710): budu 4325856 -> 3379664 B, "
            "rayskiye 2879952 -> 2384336 B; BankSizes size/loaded 4325856 -> 3379664 for "
            "key 0x4309e344. cid/ns/markers/duration/codec/station metadata unchanged.")
        (stage / MAN).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        after_tree = tree(stage)
        changed = sorted(k for k in after_tree if before_tree.get(k) != after_tree[k])
        if changed != sorted([BANK, AWC_BUDU, AWC_RAY, MAN]):
            raise na.NativeError(f"unexpected changed set {changed}")
        if any(k not in after_tree for k in before_tree):
            raise na.NativeError("a source file is missing")
        if after_tree[SOUNDS] != before_tree[SOUNDS] or after_tree[MUSIC] != before_tree[MUSIC]:
            raise na.NativeError("sounds/music resource changed")
        for rel, expect in AWC_SHA.items():
            if after_tree[rel] != expect:
                raise na.NativeError(f"staged {rel} sha mismatch after copy")
        stage.rename(dst)

    info.update(status="STAGED_ONLY", src=str(src), dst=str(dst), changed=changed,
                files=len(after_tree), readback="PASS", tree_readback="PASS",
                one_variable="owner AWC bytes -> CBR 320 B packets (<=640 gate) + BankSizes "
                             "size/loaded 4325856 -> 3379664 for 0x4309e344",
                bank_sha256_before=sha(raw_bank), bank_sha256_after=sha(bank),
                sounds_sha256=sha(raw_sounds), music_sha256=sha(raw_music),
                awc_sha256_before=OLD_AWC_SHA, awc_sha256=AWC_SHA,
                awc_bytes={AWC_BUDU: AWC_BYTES[AWC_BUDU], AWC_RAY: AWC_BYTES[AWC_RAY]},
                awc_packets=awc_packets,
                gate={"function": "FUN_144e64710", "limit_bytes": GATE_LIMIT,
                      "criterion": "max(packet_len) <= 640 and count(>640) == 0"},
                skipped_keys={
                    "0x5ad782c9": "absent from BankSizes metadata; no row to update (no row invented)",
                },
                note="BankSizes carrier is 85428c98e5b4a8a6 (schema 26, obj 0xdb84788c); "
                     "rayskiye key has no BankSizes row")
    return info


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, required=True, help="source staging directory (local-only)")
    ap.add_argument("--dst", type=Path, default=WORK / "build" / "staging-v0.41.0")
    ap.add_argument("--report", type=Path, default=WORK / "build" / "build-v0.41.0-report.json")
    a = ap.parse_args()
    info = build(a.src, a.dst)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: info[k] for k in ("status", "readback", "one_variable", "changed",
                                           "bank_sha256_after", "awc_bytes", "awc_packets",
                                           "skipped_keys")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
