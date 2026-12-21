#!/usr/bin/env python3
"""Build v0.37.0: append our container name to sounds_common pre-index table 1.

Single variable versus v0.35.0: the encoded pre-index table 1 of `sounds_common`
(schema 166, resource eea904bacae41bbe, file offset 9588019) grows by exactly 50 bytes:

  count            4990 -> 4991
  offset[4990]     230784 (0x38580)
  new name         "Core.RadioStation.flash_fm\\budu_tvoim_pesikom" + NUL = 46 bytes
  strings length   230784 -> 230832
  payload length   250744 -> 250796
  len field        250748 -> 250800

The TЗ assumed a byte-wise stream cipher and specified +50 bytes (strings 230830,
payload 250794).  The recovered codec is word-oriented: FUN_141b4b3d0 passes
`len >> 2` to the decoder, so a payload of 250794 would leave its last 2 bytes
undecoded.  We therefore mirror the stock 2-byte trailing padding after the new
name: +52 bytes total, keeping every byte of the new payload inside the
round-trip gate.  Only the table-1 length/count and the shift of downstream
bytes change; all 4991 names and their joaat hashes are unaffected.

The whole new payload is re-encoded with the recovered XTEA-like codec
(RVA 0x5541720, key f261d3db06a8b9ba4f0ca7478070b780 from hash 0xac9e7e35).
Nothing else changes: the object data, index and relocation arrays store data
offsets (all < data_len); only bytes after the grown table shift by +50.

Fail-closed gates: both round-trip SHAs, decoded read-back (4990 stock names
byte-identical + new name/joaat), full-file diff shape, Meta read-back, tail
array/object identity, tree changed-set.  See evidence/build-v0370.json.

Usage:
  python build_v0370.py [--src work/session76/staging-v0.35.0]
                        [--decoded work/session84/table1.decoded.bin]
                        [--dst work/session87/staging-v0.37.0]
                        [--report evidence/build-v0370.json]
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
import codec_recovered as codec
import build_v0360 as old_builder

WORK = REPO / "work"
SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
MAN = "vicerpf-mod.json"
SRC_VERSION = "0.35.0"
SRC_SOUNDS_SHA = old_builder.SRC_SOUNDS_SHA
DECODED_SHA = "7610ede6f5f5e9abb2e31223e3176403d47a1ff33fcb7e2e68e1f079861680ec"
KEY_WORDS = [0xF261D3DB, 0x06A8B9BA, 0x4F0CA747, 0x8070B780]
KEY_HASH = 0xAC9E7E35
NEW_NAME = "Core.RadioStation.flash_fm\\budu_tvoim_pesikom"
NEW_NAME_HASH = 0x4309E344
COUNT_OLD = 4990
COUNT_NEW = 4991
STRINGS_OLD = 230784
STRINGS_NEW = 230832
PAYLOAD_OLD = 250744
PAYLOAD_NEW = 250796
LEN_OLD = 250748
LEN_NEW = 250800
DELTA = 52


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def parse_block(decoded: bytes, count: int) -> tuple[list[int], bytes, list[bytes]]:
    offs = list(struct.unpack_from("<%dI" % count, decoded, 0))
    strings = decoded[count * 4:]
    names = []
    for i in range(count):
        a, b = offs[i], (offs[i + 1] if i + 1 < count else len(strings))
        names.append(strings[a:b])
    return offs, strings, names


def parse_arrays(tail: bytes, sref_at: int) -> dict[int, list[int]]:
    """Same exact-shape parser as radio70.arrays: [u32 count][u32 values]."""
    out: dict[int, list[int]] = {}
    p = 0
    while p < len(tail):
        if p + 4 > len(tail):
            raise na.NativeError("partial tail count")
        n = na.u32(tail, p)
        end = p + 4 + n * (8 if p == sref_at else 4)
        if end > len(tail):
            raise na.NativeError("unknown tail format")
        if p != sref_at:
            out[p] = list(struct.unpack_from("<%dI" % n, tail, p + 4))
        p = end
    return out


def rebuild(raw: bytes, decoded: bytes) -> tuple[bytes, dict]:
    t = old_builder.table1(raw)
    if (t["length"], t["count"], t["index_at"]) != (LEN_OLD, COUNT_OLD, 9838771):
        raise na.NativeError(f"unexpected table1 header {t}")
    if sha(decoded) != DECODED_SHA or len(decoded) != PAYLOAD_OLD:
        raise na.NativeError("decoded table1 is not the verified session-84 block")
    enc = raw[t["table1_at"] + 8:t["index_at"]]
    if len(enc) != PAYLOAD_OLD:
        raise na.NativeError("encoded payload length")
    if codec.words_to_bytes(codec.decode_words(codec.bytes_to_words(enc), KEY_WORDS)) != decoded:
        raise na.NativeError("codec cannot reproduce the known decoded block")

    offs, strings, names = parse_block(decoded, COUNT_OLD)
    if len(strings) != STRINGS_OLD or offs[0] != 0 or not (0 < offs[-1] < len(strings)):
        raise na.NativeError(f"old strings shape: {len(strings)}/{offs[0]}/{offs[-1]}")
    if strings[-2:] != b"\x00\x00":
        raise na.NativeError("old strings lack the 2-byte trailing padding")
    if any(offs[i] >= offs[i + 1] for i in range(COUNT_OLD - 1)):
        raise na.NativeError("old offsets are not strictly increasing")

    new_bytes = NEW_NAME.encode("ascii") + b"\x00"
    if len(new_bytes) != 46:
        raise na.NativeError(f"new name length {len(new_bytes)}, expected 46")
    if PAYLOAD_NEW % 4 or STRINGS_NEW % 4:
        raise na.NativeError("new payload is not word-aligned for the codec")
    if na.joaat(NEW_NAME.replace("\\", "/")) != NEW_NAME_HASH:
        raise na.NativeError("new name hashes to something other than 0x4309e344")

    new_offs = offs + [STRINGS_OLD]
    new_strings = strings + new_bytes + b"\x00\x00"  # mirror the stock trailing padding
    if len(new_strings) != STRINGS_NEW:
        raise na.NativeError("new strings length")
    new_decoded = struct.pack("<%dI" % COUNT_NEW, *new_offs) + new_strings
    if len(new_decoded) != PAYLOAD_NEW:
        raise na.NativeError(f"new decoded payload {len(new_decoded)}")
    new_enc = codec.words_to_bytes(codec.encode_words(codec.bytes_to_words(new_decoded), KEY_WORDS))
    if len(new_enc) != PAYLOAD_NEW:
        raise na.NativeError("new encoded payload length")
    if codec.words_to_bytes(codec.decode_words(codec.bytes_to_words(new_enc), KEY_WORDS)) != new_decoded:
        raise na.NativeError("new payload round-trip failed")

    # ---- assemble: grow table 1 by DELTA, shift everything after it -----------
    out = bytearray()
    out.extend(raw[:t["table1_at"]])
    out.extend(struct.pack("<II", LEN_NEW, COUNT_NEW))
    out.extend(new_enc)
    out.extend(raw[t["index_at"]:])
    out = bytes(out)
    if len(out) != len(raw) + DELTA:
        raise na.NativeError("output size delta")

    # ---- fail-closed read-back -----------------------------------------------
    if out[:t["table1_at"]] != raw[:t["table1_at"]]:
        raise na.NativeError("bytes before table1 changed")
    if out[t["index_at"] + DELTA:] != raw[t["index_at"]:]:
        raise na.NativeError("bytes after table1 changed without shift")
    after = na.Meta(out, "v0.37.0")
    before = na.Meta(raw, "v0.35.0")
    if after.data_len != before.data_len or after.schema != before.schema:
        raise na.NativeError("header/data changed")
    if after.tables[0] != before.tables[0]:
        raise na.NativeError("table0 changed")
    if struct.unpack_from("<II", after.tables[1], 0) != (LEN_NEW, COUNT_NEW):
        raise na.NativeError("table1 header read-back")
    if after.index_at != before.index_at + DELTA:
        raise na.NativeError("index shifted incorrectly")
    if after.index != before.index or after.tail != before.tail:
        raise na.NativeError("index/tail changed")
    if [(o.hash, o.off, o.size, o.cls) for o in after.objects] != [
            (o.hash, o.off, o.size, o.cls) for o in before.objects]:
        raise na.NativeError("object graph changed")
    ref_a, rows_a = na.sound_ref_table(after)
    ref_b, rows_b = na.sound_ref_table(before)
    if ref_a != ref_b or rows_a != rows_b or parse_arrays(after.tail, ref_a) != parse_arrays(before.tail, ref_b):
        raise na.NativeError("sref/relocation arrays changed")

    dec_out = codec.words_to_bytes(codec.decode_words(codec.bytes_to_words(new_enc), KEY_WORDS))
    offs2, strings2, names2 = parse_block(dec_out, COUNT_NEW)
    if names2[:COUNT_OLD] != names:
        raise na.NativeError("a stock name changed")
    if names2[COUNT_OLD][:46] != new_bytes or offs2[COUNT_OLD] != STRINGS_OLD:
        raise na.NativeError("new name/offset read-back")
    if na.joaat(names2[COUNT_OLD][:45].decode("ascii").replace("\\", "/")) != NEW_NAME_HASH:
        raise na.NativeError("new name joaat read-back")
    leaf = after.objects[after.by_hash[0x3A80D69F]]
    if struct.unpack_from("<I", after.obj_bytes(leaf), 2)[0] != NEW_NAME_HASH:
        raise na.NativeError("our leaf no longer references the new container key")

    info = dict(
        status="STAGED_ONLY", src_version=SRC_VERSION, codec="XTEA-like 6 rounds, RVA 0x5541720",
        key="".join("%08x" % w for w in KEY_WORDS), key_hash="0x%08x" % KEY_HASH,
        key_source_rva="0x585f3f0 -> 0x1465f92a0",
        table1_offset=t["table1_at"], count_offset=t["count_off"],
        count_before=COUNT_OLD, count_after=COUNT_NEW, new_offset=STRINGS_OLD,
        new_name=NEW_NAME, new_name_hash="0x%08x" % NEW_NAME_HASH,
        strings_before=STRINGS_OLD, strings_after=STRINGS_NEW,
        payload_before=PAYLOAD_OLD, payload_after=PAYLOAD_NEW,
        len_before=LEN_OLD, len_after=LEN_NEW, byte_delta=DELTA,
        decoded_sha256_before=sha(decoded), decoded_sha256_after=sha(dec_out),
        encoded_sha256_before=sha(enc), encoded_sha256_after=sha(new_enc),
        roundtrip_decode=sha(dec_out) == sha(new_decoded),
        roundtrip_encode=sha(codec.words_to_bytes(codec.encode_words(codec.bytes_to_words(dec_out), KEY_WORDS))) == sha(new_enc),
        sounds_sha256_before=sha(raw), sounds_sha256_after=sha(out),
        readback=dict(names=COUNT_NEW, stock_names_unchanged=True, names_joaat=True,
                      index_unchanged=True, tail_unchanged=True, objects_unchanged=True,
                      relocation_arrays_unchanged=True, sref_rows_unchanged=True),
    )
    if not (info["roundtrip_decode"] and info["roundtrip_encode"]):
        raise na.NativeError("round-trip gate is not green")
    return out, info


def tree(root: Path) -> dict[str, str]:
    if not root.is_dir():
        raise na.NativeError("missing directory: " + str(root))
    files: dict[str, str] = {}
    for d, dirs, names in os.walk(root, onerror=lambda e: (_ for _ in ()).throw(e)):
        for n in dirs + names:
            if (Path(d) / n).is_symlink():
                raise na.NativeError("link/reparse point")
        for n in names:
            p = Path(d) / n
            if not p.is_file():
                raise na.NativeError("not a regular file: " + str(p))
            files[p.relative_to(root).as_posix()] = sha(p.read_bytes())
    return files


def build(src: Path, decoded_path: Path, dst: Path) -> dict:
    src, dst = src.resolve(), dst.resolve()
    if dst.exists():
        raise na.NativeError(f"output already exists: {dst}")
    if WORK not in dst.parents:
        raise na.NativeError("output must be under work/")
    raw = (src / SOUNDS).read_bytes()
    if sha(raw) != SRC_SOUNDS_SHA:
        raise na.NativeError("sounds_common is not the v0.35.0 file")
    manifest = json.loads((src / MAN).read_text(encoding="utf-8-sig"))
    if manifest.get("version") != SRC_VERSION:
        raise na.NativeError(f"manifest version {manifest.get('version')} is not {SRC_VERSION}")
    out, info = rebuild(raw, decoded_path.read_bytes())
    before = tree(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        stage = Path(tmp) / "copy"
        shutil.copytree(src, stage)
        (stage / SOUNDS).write_bytes(out)
        manifest["version"] = "0.37.0"
        manifest["description"] = (
            "POSHLAYA MOLLY / session 87 / run 37: v0.35.0 + the decoded pre-index table 1 "
            "of sounds_common extended from 4990 to 4991 names with "
            "Core.RadioStation.flash_fm/budu_tvoim_pesikom (joaat 0x4309e344). "
            "Payload re-encoded with the recovered 6-round XTEA-like codec; all stock "
            "objects, sref rows and relocation arrays byte-identical. Not a release.")
        (stage / MAN).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        after = tree(stage)
        changed = sorted(k for k in after if before.get(k) != after[k])
        if changed != sorted([SOUNDS, MAN]):
            raise na.NativeError(f"read-back: unexpected changed set {changed}")
        if any(k not in after for k in before):
            raise na.NativeError("read-back: a source file is missing")
        stage.rename(dst)
    info.update(dst=str(dst), changed=changed, files=len(after), tree_readback="PASS")
    return info


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=WORK / "session76/staging-v0.35.0")
    ap.add_argument("--decoded", type=Path, default=WORK / "session84/table1.decoded.bin")
    ap.add_argument("--dst", type=Path, default=WORK / "session87/staging-v0.37.0")
    ap.add_argument("--report", type=Path, default=MOD / "evidence/build-v0370.json")
    a = ap.parse_args()
    info = build(a.src, a.decoded, a.dst)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: info[k] for k in ("status", "readback", "count_before", "count_after",
                                           "roundtrip_decode", "roundtrip_encode",
                                           "sounds_sha256_after")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
