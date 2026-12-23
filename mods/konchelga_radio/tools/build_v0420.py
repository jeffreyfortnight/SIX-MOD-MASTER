#!/usr/bin/env python3
"""Build v0.42.0: own station program (music only) + second track in our TL + Opus CBR 256k.

Three data-level changes on top of v0.41.0 (run 55: full track plays, D67 confirmed):

1. OWN STATION PROGRAM (D68).  Our class-16 station 0xEC536D31 is a clone of stock Flash FM
   0x89290E4E: its tail keeps Flash FM's 19 content slots (7 ours + 12 stock TLs) and 10
   category pairs (music + advert, dj_banter, ident, news, dj_banter_story, ...).  The
   scheduler picks a non-music category after each track with ~90 % probability (weight 9.5
   vs music 1.0), which is what aired stock DJ breaks / idents in run 55.  This build sets
   every one of the 19 slots to our TL (ext row 98221 -> 0x0F1BFFD1) and every one of the 10
   category pairs to (music category ext row 178 -> 0x2BE42A81, music wrapper ext row 10361
   -> 0x27E7EF58).  Only 4-byte ext-row indexes already used by the same object are written:
   no ext rows, no relocations, no stock objects change.  The class-30 ref (+0x18) is KEPT
   (the stock template 0xACBC6409 has it too); with all pairs = music only the music category
   is available to weighted_list.

2. SECOND TRACK IN OUR TL (D69).  TL 0x0F1BFFD1 was [98219 (budu), 9437 (stock 2 PHONES)].
   Row 1 becomes 98220 -> class-15 0x8F405242 (rayskiye_tsvety, authored since v0.14.0 but
   never in the TL).  Plus its container name is appended to sounds_common pre-index table 1
   (count 4991 -> 4992, name "Core.RadioStation.konchelga_fm\\rayskiye_tsvety", joaat with
   "/" = 0x7CA79C8F = container of leaf 0x70AF47E1) and its BankSizes row 0x7CA79C8F
   2879776 -> 4768224 (the row exists; v0.41.0 did not update it because it searched 0x5AD782C9).

3. QUALITY: Opus CBR 256 kbit/s / 20 ms / 48 kHz stereo (640 B payload per packet).
   FUN_144e64710 requires payload < 0x281 (640 < 641 passes); the XApu slot is 0x280 = 640 B
   and memcpy copies exactly the payload.  Source mp3s are ~254-267 kbit/s.  Both AWCs are
   rebuilt by make_awc (same stream names, cid, ns, 21 markers; only data/blocks/pages and
   BankSizes size differ): budu 6 754 800 B (13 blocks), rayskiye 4 768 224 B (10 blocks).
   BankSizes 0x4309E344 3379664 -> 6754800, 0x7CA79C8F 2879776 -> 4768224.

Nothing else changes: sounds objects/table1 other names, music objects except the 31 u32
edits, radiostationmetadata, locales, icon, manifest version/description (0.42.0).

Usage:
  python build_v0420.py [--src work/session108/staging-v0.41.0]
                        [--dst work/session110/staging-v0.42.0]
                        [--report evidence/run56/build-v0.42.0.json]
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
import build_v0410 as b41  # noqa: E402
import codec_recovered as codec  # noqa: E402
import make_awc as ma  # noqa: E402
import native_author as na  # noqa: E402

WORK = REPO / "work"
BANK = "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"
SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
AWC_BUDU = "audio.rpf/sfx/core.radiostation.flash_fm.rpf/budu_tvoim_pesikom.awc"
AWC_RAY = "audio.rpf/sfx/core.radiostation.konchelga_fm.rpf/rayskiye_tsvety.awc"
MAN = "vicerpf-mod.json"

SRC_VERSION = "0.41.0"
DST_VERSION = "0.42.0"
SRC_BANK_SHA = "738a8b6b8945ec60b430389c493b2e78038a3e052d2cfd782dbcec192cdd3b27"
SRC_SOUNDS_SHA = "b084d5e34c2be95dd7351953030345d424d795a02b27064657de4c255e240471"
SRC_MUSIC_SHA = "80ec42d3d073beac6f7345afa4a4f320d815b99895abb305d021ea1526553856"
OLD_AWC_SHA = {
    AWC_BUDU: "965e0d9329fc7c9d08e6e7bbedc5d735e63957fa0e4e2a71e694a882b792161a",
    AWC_RAY: "a4c9e447f7889f795c9dbaf0552beeb8be83213c8fda70f23e450dccbd92751e",
}
NEW_AWC_SHA = {
    AWC_BUDU: "807850bf710f9f6523a754d94a8d2f5711172dec8d656c52b6ea373021a6b52e",
    AWC_RAY: "17cbfffc1cb731302236fdefe436201188da17709043777d4edadbd0f54a134b",
}
NEW_AWC_BYTES = {AWC_BUDU: 6754800, AWC_RAY: 4768224}
AWC_SRC = {
    AWC_BUDU: MOD / "assets/audio/budu_tvoim_pesikom.awc",
    AWC_RAY: MOD / "assets/audio/rayskiye_tsvety.awc",
}
GATE_LIMIT = 640

# ---- music_common (schema 86) ------------------------------------------------
OUR_STATION = 0xEC536D31
OUR_TL = 0x0F1BFFD1
STATION_FILE_OFF = 0x6D11C4  # 8 + object data offset; verified below through Meta
OUR_ROWS = {"budu": 98219, "two_phones": 9437, "rayskiye": 98220}
SLOT_COUNT = 19
PAIR_COUNT = 10
OUR_TL_ROW = 98221
MUSIC_CAT_ROW = 178
MUSIC_WRAP_ROW = 10361
MUSIC_CAT_HASH = 0x2BE42A81
MUSIC_WRAP_HASH = 0x27E7EF58
OUR_TL_HASH = 0x0F1BFFD1
SLOTS_OURS = (0, 1, 2, 3, 4, 12, 13)
SLOTS_STOCK_ROWS = {
    5: 10347, 6: 10348, 7: 10349, 8: 10350, 9: 10351, 10: 10352, 11: 10353,
    14: 10356, 15: 10357, 16: 10358, 17: 10359, 18: 10360,
}
PAIRS_BEFORE = (
    (178, 10361), (9049, 10274), (10272, 10273), (10270, 10271), (8870, 9938),
    (9276, 10273), (10362, 10273), (10363, 10273), (9766, 10271), (9768, 10271),
)

# ---- sounds_common (schema 166) table 1 --------------------------------------
T0_LEN, T0_COUNT = 7772, 592
T1_LEN_OLD, T1_COUNT_OLD, T1_INDEX_AT_OLD = 250800, 4991, 9838823
T1_DECODED_SHA_OLD = "221d216f3a1363a5696a4c62e6ba6570dc00d103972bda0d3f137a3aca47c926"
T1_STRINGS_OLD = 230832
T1_PAYLOAD_OLD = 250796
T1_CODEC_KEY = [0xF261D3DB, 0x06A8B9BA, 0x4F0CA747, 0x8070B780]
T1_OLD_LAST_NAME = b"Core.RadioStation.flash_fm\\budu_tvoim_pesikom"
T1_OLD_LAST_HASH = 0x4309E344
T1_NEW_NAME = "Core.RadioStation.konchelga_fm\\rayskiye_tsvety"
T1_NEW_HASH = 0x7CA79C8F
T1_DELTA = 52
RAY_LEAF = 0x70AF47E1
BUDU_CONTAINER = 0x4309E344

# ---- BankSizes (schema 26, obj 0xDB84788C) ----------------------------------
BANK_OBJ = 0xDB84788C
BANK_ROWS_BEFORE = {
    0x4309E344: (0x4309E344, 3379664, 3379664, 2048, 0x2DF83B87, 2),
    0x7CA79C8F: (0x7CA79C8F, 2879776, 2879776, 2048, 0x2DF83B87, 2),
}
BANK_ROWS_AFTER = {
    0x4309E344: (0x4309E344, 6754800, 6754800, 2048, 0x2DF83B87, 2),
    0x7CA79C8F: (0x7CA79C8F, 4768224, 4768224, 2048, 0x2DF83B87, 2),
}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def patch_music(raw: bytes) -> tuple[bytes, dict]:
    """In-place ext-row index edits in our class-16 station and our TL; nothing else."""
    m0 = na.Meta(raw, "v0.41.0-music")
    if m0.schema != 86:
        raise na.NativeError(f"music schema {m0.schema}")
    st = m0.objects[m0.by_hash[OUR_STATION]]
    tl = m0.objects[m0.by_hash[OUR_TL]]
    if 8 + st.off != STATION_FILE_OFF:
        raise na.NativeError(f"station file offset 0x{8 + st.off:x} != 0x{STATION_FILE_OFF:x}")
    if st.cls != 16 or st.size != 408 or tl.cls != 17:
        raise na.NativeError("station/TL shape changed")

    def u32_data(off: int) -> int:
        return na.u32(m0.data, off)

    # --- verify the exact v0.41.0 state --------------------------------------
    if u32_data(tl.off + 0x48) != 2:
        raise na.NativeError("TL count is not 2 (dbg-TL1 staging passed by mistake?)")
    rows_before = (u32_data(tl.off + 0x4C), u32_data(tl.off + 0x50))
    if rows_before != (OUR_ROWS["budu"], OUR_ROWS["two_phones"]):
        raise na.NativeError(f"TL rows {rows_before}")
    if u32_data(st.off + 0x3C) != SLOT_COUNT or u32_data(st.off + 0x124) != PAIR_COUNT:
        raise na.NativeError("slot/pair count changed")
    for i in range(SLOT_COUNT):
        ref, nxt, cond = struct.unpack_from("<III", m0.data, st.off + 0x40 + 12 * i)
        want = OUR_TL_ROW if i in SLOTS_OURS else SLOTS_STOCK_ROWS[i]
        if ref != want or nxt != 0xFFFFFFFF or cond != 0:
            raise na.NativeError(f"slot {i} unexpected: {ref}/{nxt:#x}/{cond}")
    for i in range(PAIR_COUNT):
        cat, wrap = struct.unpack_from("<II", m0.data, st.off + 0x128 + 8 * i)
        if (cat, wrap) != PAIRS_BEFORE[i]:
            raise na.NativeError(f"pair {i} unexpected: {cat}/{wrap}")
    if (u32_data(st.off + 0x178), struct.unpack_from("<III", m0.data, st.off + 0x17C)) != (1, (178, 64, 2)):
        raise na.NativeError("third array changed")

    out = bytearray(raw)
    expect_u32: dict[int, int] = {}
    base_st = 8 + st.off
    # TL row 1: stock 2 PHONES -> rayskiye class-15
    struct.pack_into("<I", out, 8 + tl.off + 0x50, OUR_ROWS["rayskiye"])
    expect_u32[8 + tl.off + 0x50] = OUR_ROWS["rayskiye"]
    # 12 stock slots -> our TL
    for i in SLOTS_STOCK_ROWS:
        off = base_st + 0x40 + 12 * i
        struct.pack_into("<I", out, off, OUR_TL_ROW)
        expect_u32[off] = OUR_TL_ROW
    # 9 non-music pairs -> (music category, music wrapper)
    for i in range(1, PAIR_COUNT):
        off = base_st + 0x128 + 8 * i
        struct.pack_into("<II", out, off, MUSIC_CAT_ROW, MUSIC_WRAP_ROW)
        expect_u32[off] = MUSIC_CAT_ROW
        expect_u32[off + 4] = MUSIC_WRAP_ROW
    out_b = bytes(out)

    # --- fail-closed read-back ------------------------------------------------
    diffs = [i for i in range(len(raw)) if raw[i] != out_b[i]]
    allowed: set[int] = set()
    for off, val in expect_u32.items():
        old = struct.unpack_from("<I", raw, off)[0]
        for k in range(4):
            if ((old >> (8 * k)) & 0xFF) != ((val >> (8 * k)) & 0xFF):
                allowed.add(off + k)
    if not diffs or not set(diffs) <= allowed:
        raise na.NativeError(f"unexpected diff offsets {sorted(set(diffs) - allowed)[:10]}")
    m1 = na.Meta(out_b, "v0.42.0-music")
    if (m1.schema, m1.data_len) != (m0.schema, m0.data_len):
        raise na.NativeError("music header changed")
    if m1.index != m0.index or m1.tail != m0.tail or m1.tables != m0.tables:
        raise na.NativeError("music index/tail/tables changed")
    if (m1.ext, m1.ext_rel) != (m0.ext, m0.ext_rel):
        raise na.NativeError("music ext/relocation tables changed")
    if [(o.hash, o.off, o.size, o.cls) for o in m1.objects] != [
            (o.hash, o.off, o.size, o.cls) for o in m0.objects]:
        raise na.NativeError("music object graph changed")
    # semantic read-back
    tl1 = m1.objects[m1.by_hash[OUR_TL]]
    rows1 = (na.u32(m1.data, tl1.off + 0x4C), na.u32(m1.data, tl1.off + 0x50))
    if rows1 != (OUR_ROWS["budu"], OUR_ROWS["rayskiye"]) or na.u32(m1.data, tl1.off + 0x48) != 2:
        raise na.NativeError(f"TL read-back {rows1}")
    if m1.ext[rows1[0]] != (0x29C9079D, 4) or m1.ext[rows1[1]] != (0x8F405242, 4):
        raise na.NativeError("TL rows do not resolve to our class-15 objects")
    st1 = m1.objects[m1.by_hash[OUR_STATION]]
    for i in range(SLOT_COUNT):
        ref = na.u32(m1.data, st1.off + 0x40 + 12 * i)
        if ref != OUR_TL_ROW or m1.ext[ref] != (OUR_TL_HASH, 4):
            raise na.NativeError(f"slot {i} read-back failed")
    for i in range(PAIR_COUNT):
        cat, wrap = struct.unpack_from("<II", m1.data, st1.off + 0x128 + 8 * i)
        if (cat, wrap) != (MUSIC_CAT_ROW, MUSIC_WRAP_ROW):
            raise na.NativeError(f"pair {i} read-back failed")
    if m1.ext[MUSIC_CAT_ROW] != (MUSIC_CAT_HASH, 4) or m1.ext[MUSIC_WRAP_ROW] != (MUSIC_WRAP_HASH, 4):
        raise na.NativeError("music category/wrapper rows do not resolve")
    info = dict(
        station=f"0x{OUR_STATION:08x}", tl=f"0x{OUR_TL:08x}", station_file_off=f"0x{STATION_FILE_OFF:x}",
        tl_rows_before=[OUR_ROWS["budu"], OUR_ROWS["two_phones"]],
        tl_rows_after=[OUR_ROWS["budu"], OUR_ROWS["rayskiye"]],
        slots_stock_to_music=len(SLOTS_STOCK_ROWS), slots_total=SLOT_COUNT,
        pairs_to_music=PAIR_COUNT - 1, pairs_total=PAIR_COUNT,
        u32_edits=len(expect_u32), diff_bytes=len(diffs),
        ext_rows_len=len(m1.ext), reloc_entries=len(m1.ext_rel),
        music_sha256_before=sha(raw), music_sha256_after=sha(out_b),
    )
    return out_b, info


def patch_table1(raw: bytes) -> tuple[bytes, dict]:
    """Append the rayskiye container name to sounds_common pre-index table 1 (4991 -> 4992)."""
    schema, dlen = struct.unpack_from("<II", raw, 0)
    if schema != na.SCHEMA_SOUNDS or na.u32(raw, 8) != na.MAGIC:
        raise na.NativeError("not a schema-166 audMetadata")
    q = 8 + dlen
    len0, count0 = struct.unpack_from("<II", raw, q)
    q2 = q + 4 + len0
    len1, count1 = struct.unpack_from("<II", raw, q2)
    index_at = q2 + 4 + len1
    if (len0, count0) != (T0_LEN, T0_COUNT):
        raise na.NativeError(f"table0 shape {len0}/{count0}")
    if (len1, count1, index_at) != (T1_LEN_OLD, T1_COUNT_OLD, T1_INDEX_AT_OLD):
        raise na.NativeError(f"table1 shape {len1}/{count1}/{index_at}")
    enc = raw[q2 + 8:index_at]
    if len(enc) != T1_PAYLOAD_OLD:
        raise na.NativeError("encoded payload length")
    dec = codec.words_to_bytes(codec.decode_words(codec.bytes_to_words(enc), T1_CODEC_KEY))
    if len(dec) != T1_PAYLOAD_OLD or sha(dec) != T1_DECODED_SHA_OLD:
        raise na.NativeError("decoded table1 is not the verified v0.41.0 block")

    offs = list(struct.unpack_from("<%dI" % T1_COUNT_OLD, dec, 0))
    strings = dec[T1_COUNT_OLD * 4:]
    if len(strings) != T1_STRINGS_OLD or offs[0] != 0 or offs[-1] != 230784:
        raise na.NativeError(f"old strings shape {len(strings)}/{offs[0]}/{offs[-1]}")
    if any(offs[i] >= offs[i + 1] for i in range(T1_COUNT_OLD - 1)):
        raise na.NativeError("old offsets are not strictly increasing")
    last = strings[offs[-1]:]
    if last[:len(T1_OLD_LAST_NAME)] != T1_OLD_LAST_NAME:
        raise na.NativeError("last stock+v0.37 name is not our budu container")

    new_bytes = T1_NEW_NAME.encode("ascii") + b"\x00"
    if len(new_bytes) != 47:
        raise na.NativeError(f"new name length {len(new_bytes)}")
    if na.joaat(T1_NEW_NAME.replace("\\", "/")) != T1_NEW_HASH:
        raise na.NativeError("new name joaat mismatch")
    pad = (-(len(strings) + len(new_bytes))) % 4
    new_strings = strings + new_bytes + b"\x00" * pad
    new_offs = offs + [T1_STRINGS_OLD]
    count_new = T1_COUNT_OLD + 1
    new_dec = struct.pack("<%dI" % count_new, *new_offs) + new_strings
    if len(new_dec) % 4 or len(new_dec) != T1_PAYLOAD_OLD + T1_DELTA or len(new_strings) != T1_STRINGS_OLD + 48:
        raise na.NativeError(f"new payload shape {len(new_dec)}/{len(new_strings)}")
    new_enc = codec.words_to_bytes(codec.encode_words(codec.bytes_to_words(new_dec), T1_CODEC_KEY))
    if len(new_enc) != len(new_dec):
        raise na.NativeError("encoded length")
    if codec.words_to_bytes(codec.decode_words(codec.bytes_to_words(new_enc), T1_CODEC_KEY)) != new_dec:
        raise na.NativeError("payload round-trip failed")

    len_new = 4 + len(new_enc)
    out = raw[:q2] + struct.pack("<II", len_new, count_new) + new_enc + raw[index_at:]
    if len(out) != len(raw) + T1_DELTA:
        raise na.NativeError("sounds size delta")

    # --- fail-closed read-back ------------------------------------------------
    if out[:q2] != raw[:q2]:
        raise na.NativeError("sounds header/table0 changed")
    if out[index_at + T1_DELTA:] != raw[index_at:]:
        raise na.NativeError("sounds bytes after table1 changed")
    before = na.Meta(raw, "v0.41.0-sounds")
    after = na.Meta(out, "v0.42.0-sounds")
    if (after.schema, after.data_len) != (before.schema, before.data_len):
        raise na.NativeError("sounds header changed")
    if after.tables[0] != before.tables[0]:
        raise na.NativeError("sounds table0 changed")
    if struct.unpack_from("<II", after.tables[1], 0) != (len_new, count_new):
        raise na.NativeError("sounds table1 header read-back")
    if after.index_at != before.index_at + T1_DELTA:
        raise na.NativeError("sounds index shift")
    if after.index != before.index or after.tail != before.tail:
        raise na.NativeError("sounds index/tail changed")
    if [(o.hash, o.off, o.size, o.cls) for o in after.objects] != [
            (o.hash, o.off, o.size, o.cls) for o in before.objects]:
        raise na.NativeError("sounds object graph changed")
    dec2 = codec.words_to_bytes(codec.decode_words(codec.bytes_to_words(new_enc), T1_CODEC_KEY))
    offs2 = list(struct.unpack_from("<%dI" % count_new, dec2, 0))
    strings2 = dec2[count_new * 4:]
    if strings2[:T1_STRINGS_OLD] != strings or offs2[:T1_COUNT_OLD] != offs:
        raise na.NativeError("a previous name/offset changed")
    if offs2[-1] != T1_STRINGS_OLD or not strings2[offs2[-1]:].startswith(new_bytes):
        raise na.NativeError("new name read-back")
    if na.joaat(strings2[offs2[-1]:].split(b"\x00", 1)[0].decode("ascii").replace("\\", "/")) != T1_NEW_HASH:
        raise na.NativeError("new name joaat read-back")
    leaf = after.objects[after.by_hash[RAY_LEAF]]
    if struct.unpack_from("<I", after.obj_bytes(leaf), 2)[0] != T1_NEW_HASH:
        raise na.NativeError("rayskiye leaf no longer references the new key")
    leaf_b = after.objects[after.by_hash[0x3A80D69F]]
    if struct.unpack_from("<I", after.obj_bytes(leaf_b), 2)[0] != BUDU_CONTAINER:
        raise na.NativeError("budu leaf container changed")
    info = dict(count_before=T1_COUNT_OLD, count_after=count_new, new_name=T1_NEW_NAME,
                new_name_hash=f"0x{T1_NEW_HASH:08x}", new_offset=T1_STRINGS_OLD,
                strings_before=T1_STRINGS_OLD, strings_after=len(new_strings),
                payload_before=T1_PAYLOAD_OLD, payload_after=len(new_dec),
                len_before=T1_LEN_OLD, len_after=len_new, byte_delta=T1_DELTA,
                table1_at=q2, index_at_before=index_at, index_at_after=after.index_at,
                roundtrip=True, decoded_sha256_after=sha(dec2),
                sounds_sha256_before=sha(raw), sounds_sha256_after=sha(out))
    return out, info


def patch_bank(raw: bytes) -> tuple[bytes, dict]:
    """Update BankSizes size/loaded for both of our containers."""
    out = bytearray(raw)
    changed: dict[str, dict] = {}
    for key in (0x4309E344, 0x7CA79C8F):
        rows = b41.find_rows(raw, key)
        if len(rows) != 1:
            raise na.NativeError(f"expected one BankSizes row for 0x{key:08x}, got {len(rows)}")
        at, row = rows[0]
        if row != BANK_ROWS_BEFORE[key]:
            raise na.NativeError(f"BankSizes row 0x{key:08x} mismatch: {row}")
        struct.pack_into("<II", out, at + 4, BANK_ROWS_AFTER[key][1], BANK_ROWS_AFTER[key][2])
        changed[f"0x{key:08x}"] = dict(offset=at,
                                       before=[hex(x) for x in BANK_ROWS_BEFORE[key]],
                                       after=[hex(x) for x in BANK_ROWS_AFTER[key]])
    out_b = bytes(out)
    diffs = [i for i in range(len(raw)) if raw[i] != out_b[i]]
    allowed = {c["offset"] + k for c in changed.values() for k in (4, 5, 6, 7, 8, 9, 10, 11)}
    if not diffs or not set(diffs) <= allowed:
        raise na.NativeError(f"unexpected BankSizes diff {diffs[:20]}")
    for key in (0x4309E344, 0x7CA79C8F):
        if b41.find_rows(out_b, key) != [(changed[f"0x{key:08x}"]["offset"], BANK_ROWS_AFTER[key])]:
            raise na.NativeError(f"BankSizes read-back failed 0x{key:08x}")
    before, after = na.Meta(raw, "v0.41.0-bank"), na.Meta(out_b, "v0.42.0-bank")
    if (before.schema, before.index, before.tail) != (after.schema, after.index, after.tail):
        raise na.NativeError("BankSizes header/index/tail changed")
    if [(o.hash, o.off, o.size, o.cls) for o in before.objects] != [
            (o.hash, o.off, o.size, o.cls) for o in after.objects]:
        raise na.NativeError("BankSizes object graph changed")
    obj = after.objects[after.by_hash[BANK_OBJ]]
    n_rows = (obj.size - 12) // 24
    info = dict(rows=n_rows, diff_bytes=len(diffs), rows_changed=changed,
                bank_sha256_before=sha(raw), bank_sha256_after=sha(out_b))
    return out_b, info


def check_awc(rel: str) -> dict:
    raw = AWC_SRC[rel].read_bytes()
    if sha(raw) != NEW_AWC_SHA[rel] or len(raw) != NEW_AWC_BYTES[rel]:
        raise na.NativeError(f"asset {AWC_SRC[rel].name}: sha/size mismatch ({len(raw)} B, {sha(raw)[:16]})")
    info = b41.scan_packets(raw)
    if info["max"] > GATE_LIMIT or info["over_gate"] != 0 or info["pages_first_over_gate"] != 0:
        raise na.NativeError(f"asset {AWC_SRC[rel].name}: packet gate violated {info}")
    if info["min"] != 640 or info["max"] != 640 or info["unique"] != 1:
        raise na.NativeError(f"asset {AWC_SRC[rel].name}: not CBR 256k (640 B): {info}")
    want_cid = 0x17082B91 if rel == AWC_BUDU else 0x08DE8DA2
    want_ns = 18848696 if rel == AWC_BUDU else 13297216
    want_pk = 9818 if rel == AWC_BUDU else 6926
    if (info["cid"], info["ns"], info["packets"], len(info["markers"])) != (want_cid, want_ns, want_pk, 21):
        raise na.NativeError(f"asset {AWC_SRC[rel].name}: header keys changed {info['cid']:#x}/{info['ns']}/{info['packets']}")
    return {k: info[k] for k in ("packets", "min", "max", "over_gate", "unique", "pages",
                                 "pages_first_over_gate", "pages_first_max", "blocks", "ns", "cid")}


def build(src: Path, dst: Path) -> dict:
    src, dst = src.resolve(), dst.resolve()
    if dst.exists():
        raise na.NativeError(f"output already exists: {dst}")
    if WORK not in dst.parents:
        raise na.NativeError("output must be under work/")
    raw_bank = (src / BANK).read_bytes()
    raw_sounds = (src / SOUNDS).read_bytes()
    raw_music = (src / MUSIC).read_bytes()
    if sha(raw_bank) != SRC_BANK_SHA or sha(raw_sounds) != SRC_SOUNDS_SHA or sha(raw_music) != SRC_MUSIC_SHA:
        raise na.NativeError("source staging is not the verified v0.41.0 tree")
    manifest = json.loads((src / MAN).read_text(encoding="utf-8-sig"))
    if manifest.get("version") != SRC_VERSION:
        raise na.NativeError(f"manifest version {manifest.get('version')} != {SRC_VERSION}")
    for rel, expect in OLD_AWC_SHA.items():
        if sha((src / rel).read_bytes()) != expect:
            raise na.NativeError(f"source {rel} is not the v0.41.0 AWC")
    packets = {rel: check_awc(rel) for rel in NEW_AWC_SHA}
    new_music, music_info = patch_music(raw_music)
    new_sounds, t1_info = patch_table1(raw_sounds)
    new_bank, bank_info = patch_bank(raw_bank)

    before_tree = b41.tree(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        stage = Path(tmp) / "copy"
        shutil.copytree(src, stage)
        (stage / MUSIC).write_bytes(new_music)
        (stage / SOUNDS).write_bytes(new_sounds)
        (stage / BANK).write_bytes(new_bank)
        for rel in NEW_AWC_SHA:
            (stage / rel).write_bytes(AWC_SRC[rel].read_bytes())
        manifest["version"] = DST_VERSION
        manifest["description"] = (
            "POSHLAYA MOLLY / session 110 / run 56: v0.41.0 + own station program (all 19 slots and "
            "10 category pairs -> music; stock DJ/ident/advert/news categories removed from our "
            "station), second track rayskiye_tsvety in TL 0x0F1BFFD1 (rows 98219, 98220) + table1 "
            "4992nd container name 0x7CA79C8F, both owner AWCs rebuilt from Opus CBR 256k/20 ms "
            "(640 B packets; gate FUN_144e64710 limit 640 passes): budu 6754800 B, rayskiye "
            "4768224 B; BankSizes size/loaded 0x4309E344 3379664 -> 6754800, 0x7CA79C8F "
            "2879776 -> 4768224. Stock objects, other names, metadata, locales, icon unchanged.")
        (stage / MAN).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        after_tree = b41.tree(stage)
        changed = sorted(k for k in after_tree if before_tree.get(k) != after_tree[k])
        want_changed = sorted([BANK, SOUNDS, MUSIC, AWC_BUDU, AWC_RAY, MAN])
        if changed != want_changed:
            raise na.NativeError(f"unexpected changed set {changed}")
        if any(k not in after_tree for k in before_tree):
            raise na.NativeError("a source file is missing")
        for rel, expect in NEW_AWC_SHA.items():
            if after_tree[rel] != expect:
                raise na.NativeError(f"staged {rel} sha mismatch after copy")
        stage.rename(dst)

    return dict(
        status="STAGED_ONLY", src=str(src), dst=str(dst), version=DST_VERSION,
        changed=changed, files=len(after_tree), readback="PASS", tree_readback="PASS",
        gate={"function": "FUN_144e64710", "limit_bytes": GATE_LIMIT,
              "criterion": "payload len < 0x281  <=>  len <= 640; CBR 256k/20ms payload = 640"},
        awc_packets=packets, awc_bytes={k: NEW_AWC_BYTES[k] for k in NEW_AWC_BYTES},
        awc_sha256=NEW_AWC_SHA, old_awc_sha256=OLD_AWC_SHA,
        music=music_info, table1=t1_info, bank=bank_info,
        one_variable_notes=[
            "program: class-16 0xEC536D31 — 12 stock slots -> our TL row 98221; 9 pairs -> (178, 10361)",
            "track2: TL row 1 9437 -> 98220; table1 +name 0x7CA79C8F; BankSizes 0x7CA79C8F 2879776 -> 4768224",
            "quality: AWC CBR 128k (320 B) -> CBR 256k (640 B) for both tracks; BankSizes 0x4309E344 -> 6754800",
        ],
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=WORK / "session108/staging-v0.41.0")
    ap.add_argument("--dst", type=Path, default=WORK / "session110/staging-v0.42.0")
    ap.add_argument("--report", type=Path, default=MOD / "evidence/run56/build-v0.42.0.json")
    a = ap.parse_args()
    info = build(a.src, a.dst)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"STAGED {info['dst']} v{info['version']} changed={info['changed']}")
    print(f"report: {a.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
