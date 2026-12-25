#!/usr/bin/env python3
"""Build v0.43.0: music-only class-30/31 program, rayskiye AWC inside flash_fm bank, loudness norm.

On top of v0.42.0 (run 56: budu plays on 256k CBR and news aired once for 196 s; rayskiye was
selected with d350=138.513 s but never sounded):

1. MUSIC-ONLY PROGRAM VIA CLASS-16 +0x18 -> NEW CLASS-30 -> NEW CLASS-31 (RE-proven scheduler).
   Run 56 proved v0.42.0's class-16 slot/pair edits (all -> our TL / music pair (178, 10361)) do NOT
   stop news: `category_select` (0x1CB250) takes its class-31 program from `cls16+0x18` ->
   class-30 (active category pair match, else u32 `+8` default) and calls `program_select`
   (0x1CB460) -> `weighted_list` (0x1CB630).  `weighted_list` enumerates the class-31 entries'
   categories and filters them by `category_avail` (0x1CB9C0), which checks the global manager
   map `[[DAT_14AB5CDF8]+0x860]` FIRST (and news 0xF2E0DEB8 is globally present there via stock
   TLs 0x9217CCCD / 0x1023B7BD referenced by class-2 0xE44B0965 — stock data we must not touch).
   So even with our class-16 pairs = music, default class-30 `+8` (`11087`, template 0x43623A0F)
   contains class-31 entry for news category (ext row 8870 -> 0xF2E0DEB8).

   Fix (touches ONLY our station's +0x18 u32 + two new appended objects, no stock edits):
   - NEW class-31 (hash 0x08316417, ext row 98223) = byte-exact clone of stock class-31
     `ext[11091]` object 0x0361AF68 (20 B): entry count 1, entry 0 `(cat_row=178 (0x2BE42A81 music,
     class 28), nsub=1, subref_row=11099 -> 0xD5DC2864 cls 33 (0x21), byte1=0xa8 (&3==0), +8 float
     1.0f)`.  With list_count == 1, program_select can only return the music category.
   - NEW class-30 (hash 0xEB1CEDD0, ext row 98224) = 96 B layout clone of stock class-30
     0x230ACF1D with u32 `+8` default = our class-31 row and all 10 `(cat, prog)` pairs =
     `(178, our_c31_row)` (21 relocations at data offsets [8, 16, 20, ..., 92]).
   - Station 0xEC536D31 `+0x18` u32: `10341` (stock 0x230ACF1D) -> our class-30 ext row.
   Both branches of category_select (active category matched in pairs, or default `+8`) now
   yield our single-entry music class-31.  Stock class-30 0x230ACF1D, class-31 0x43623A0F and
   class-23 wrapper 0x27E7EF58 stay byte-identical for stock stations.  Also keeps v0.42.0's
   class-16 slots (19 -> our TL row 98221) and pairs (10 -> (178, 10361)) unchanged.

2. RAYSKIYE AWC PACKAGING (root cause of silence proven with `vicerpf ls`/`cat` + SHA-256).
   In v0.42.0 staging rayskiye was at
   `audio.rpf/sfx/core.radiostation.konchelga_fm.rpf/rayskiye_tsvety.awc`.  Because
   `core.radiostation.konchelga_fm.rpf` does NOT exist inside `game/audio.rpf` (nor in stock),
   vicerpf's `archive_parts` resolved the top-level archive to `audio.rpf` and `rebuild` added
   the AWC as a TOP-LEVEL entry `audio.rpf/e03bf3d2440c477d` (verified in installed mod RPF:
   104 top-level entries vs stock 103, `e03bf3d2440c477d` 4 768 224 B sha 17cbfffc...).  It sat
   outside every radio bank RPF, so the bank loader never saw it.
   v0.43.0 stages it at `audio.rpf/sfx/core.radiostation.flash_fm.rpf/rayskiye_tsvety.awc` so
   vicerpf's `nested` branch puts it INSIDE the existing `core.radiostation.flash_fm.rpf` next
   to budu (which works).  The phantom path and `packlist_rel.txt` override are removed from
   staging AND from `vicerpf-mod.json` `files` (install rebuilds touched archives from pristine
   game files, so the stray root entry disappears and `packlist_rel.txt` reverts to stock).
   Metadata wiring updated consistently:
   - table1 string index 4991 (0x137f — index UNCHANGED so `p1c0=0x137f` still applies):
     `Core.RadioStation.konchelga_fm\\rayskiye_tsvety` ->
     `Core.RadioStation.flash_fm\\rayskiye_tsvety`, all 4992 offsets unchanged.
     New joaat ("/" form) = 0x5AD782C9 (old key 0x7CA79C8F removed).
   - leaf 0x70AF47E1 bytes [2:6] (container key): 0x7CA79C8F -> 0x5AD782C9
     (wave u32 [6:10] = 0x08DE8DA2 unchanged, duration 138513 ms unchanged).
   - BankSizes row key 0x7CA79C8F -> 0x5AD782C9 with size=loaded=4768224.

3. LOUDNESS NORMALIZATION TO MEASURED STOCK FLASH FM.
   Stock 15 Flash FM tracks measured via vicerpf -> WAV -> ffmpeg ebur128: median I = -10.3 LUFS
   (range -14.7..-9.5), TP median -0.2 dBTP.  v0.42.0 owner tracks measured -6.5 LUFS / +2.7 dBTP
   (budu) and -6.9 LUFS / +2.0 dBTP (rayskiye) — 3.4-3.8 LU louder than stock.  Re-encoded from
   the owner MP3s with ffmpeg libopus CBR 256k / 20 ms / 48 kHz stereo and gain -3.8 dB (budu) /
   -3.4 dB (rayskiye), rebuilt with make_awc using the SAME markers (21), stream names (cid
   0x17082B91 / 0x08DE8DA2) and pre_skip/granule (ns 18848696 / 13297216, AWC sizes 6754800 /
   4768224 unchanged).  This build re-measures both staged AWCs end-to-end (wrapper RPF +
   `vicerpf cat` SHA-256 byte proof + `vicerpf convert --wav` + ebur128) and fails closed if
   |I - stock_I_median| > 0.3 LU or TP > -1.0 dBTP.

Usage:
  python build_v0430.py --src <local-staging-v0.42.0>
                        [--dst work/build/staging-v0.43.0]
                        [--report work/build/build-v0.43.0-report.json]
Note: historical builder and shared helper module (imported by editor_build.py).
Needs local AWC/Opus assets (mods/konchelga_radio/assets/audio is not in git).
"""
from __future__ import annotations

import argparse
from collections import Counter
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
import loudness_measure as lm  # noqa: E402
import make_awc as ma  # noqa: E402
import native_author as na  # noqa: E402

WORK = REPO / "work"
VICERPF = WORK / "vicerpf-src/target/release/vicerpf.exe"
GAME_EXE = Path(r"C:/unreal_project/jeff_alpha_project/game_scarlett_master.exe")
HOOKS_C = MOD / "vise/konchelga_runtime_hooks.c"

BANK = "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"
SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
PACKLIST_REL = "audio.rpf/core.metadata.rpf/config/packlist_rel.txt"
AWC_BUDU = "audio.rpf/sfx/core.radiostation.flash_fm.rpf/budu_tvoim_pesikom.awc"
AWC_RAY = "audio.rpf/sfx/core.radiostation.flash_fm.rpf/rayskiye_tsvety.awc"
OLD_AWC_RAY = "audio.rpf/sfx/core.radiostation.konchelga_fm.rpf/rayskiye_tsvety.awc"
MAN = "vicerpf-mod.json"

SRC_VERSION = "0.42.0"
DST_VERSION = "0.43.0"
SRC_MUSIC_SHA = "f27bfa8a298a5bd7bcddf5944a4ba247a4ae5440a1f98e1d27a84930a8e760b4"
SRC_SOUNDS_SHA = "5774b5607f10fc2ed50391440b5544ded92008c6fb9a17ea43947369d4a0db1e"
SRC_BANK_SHA = "cf7d4ec5b1cfcabcb10daef7b4ae1a2bc6b684f40bae3bd10df0a7f2b37fd13e"
SRC_PACKLIST_SHA = "7b6fd7915237cb6be31c85c4e21a3f444f6e0ec180ffda64decd7cea3aca98ae"
STOCK_PACKLIST_SHA = "2d39123d7ec9b01da15bfb958fbaf99132ed795122ef594db9b6f198fb77067c"
SRC_OLD_AWC_SHA = {
    AWC_BUDU: "807850bf710f9f6523a754d94a8d2f5711172dec8d656c52b6ea373021a6b52e",
    OLD_AWC_RAY: "17cbfffc1cb731302236fdefe436201188da17709043777d4edadbd0f54a134b",
}
NEW_AWC_SHA = {
    AWC_BUDU: "9eec87db86da98fce642180161b62457b23710eec88ca44d12e46f7c2f134152",
    AWC_RAY: "171827ab82634dcf624eee5f81a620f0e767a86a91c77794b1c97934edda3607",
}
NEW_AWC_BYTES = {AWC_BUDU: 6754800, AWC_RAY: 4768224}
AWC_SRC = {
    AWC_BUDU: MOD / "assets/audio/budu_tvoim_pesikom.awc",
    AWC_RAY: MOD / "assets/audio/rayskiye_tsvety.awc",
}
GAIN_DB_APPLIED = {AWC_BUDU: -3.8, AWC_RAY: -3.4}
BEFORE_LOUDNESS_V0420 = {
    AWC_BUDU: {"I": -6.5, "TP": 2.7, "LRA": 6.6},
    AWC_RAY: {"I": -6.9, "TP": 2.0, "LRA": 3.1},
}
SOURCE_MP3_SHA256 = {
    "budu": "8e07797424c132969dddce32845177f4bd7705330153ad27526880ab6a88e46e",
    "rayskiye": "462e319ea4b0e0ac99a69565d510c212d9d37143ca22c02b0eedb9b886d3f33a",
}
GATE_LIMIT = 640

# ---- music_common (schema 86) ------------------------------------------------
OUR_STATION = 0xEC536D31
OUR_TL = 0x0F1BFFD1
OUR_TL_HASH = 0x0F1BFFD1
OUR_TL_ROW = 98221
SLOT_COUNT = 19
PAIR_COUNT = 10
STOCK_CLASS30_HASH = 0x230ACF1D
STOCK_CLASS30_ROW = 10341
STOCK_TEMPLATE_C31_ROW = 11091
STOCK_TEMPLATE_C31_HASH = 0x0361AF68
STOCK_WEIGHT_SUBREF_ROW = 11099
STOCK_WEIGHT_SUBREF_HASH = 0xD5DC2864
MUSIC_CAT_ROW = 178
MUSIC_CAT_HASH = 0x2BE42A81
MUSIC_WRAP_ROW = 10361
NEWS_CAT_ROW = 8870
NEWS_CAT_HASH = 0xF2E0DEB8

OUR_C31_HASH = 0x08316417  # joaat("konchelga_music_only_program")
OUR_C30_HASH = 0xEB1CEDD0  # joaat("konchelga_music_only_map")
C31_SIZE = 20
C30_SIZE = 96
C31_ENTRY_COUNT = 1
C31_SUBREF_COUNT = 1
C30_PAIR_COUNT = 10
C31_REL_DATA_OFF = (8, 16)
C30_REL_DATA_OFF = tuple([8] + list(range(16, 96, 4)))

# ---- sounds_common (schema 166) table 1 & leaf -------------------------------
T0_LEN, T0_COUNT = 7772, 592
T1_LEN_OLD, T1_COUNT_OLD = 250852, 4992
T1_PAYLOAD_OLD = 250848
T1_STRINGS_OLD = 230880
T1_OFFS_LAST3_OLD = (230784, 230832, 230880)  # 4990 start, 4991 start, end
T1_OLD_RAY_NAME = b"Core.RadioStation.konchelga_fm\\rayskiye_tsvety"
T1_NEW_RAY_NAME = b"Core.RadioStation.flash_fm\\rayskiye_tsvety"
T1_BUDU_NAME = b"Core.RadioStation.flash_fm\\budu_tvoim_pesikom"
OLD_RAY_CONTAINER = 0x7CA79C8F
NEW_RAY_CONTAINER = 0x5AD782C9  # joaat("Core.RadioStation.flash_fm/rayskiye_tsvety")
BUDU_CONTAINER = 0x4309E344
RAY_LEAF = 0x70AF47E1
BUDU_LEAF = 0x3A80D69F
T1_CODEC_KEY = [0xF261D3DB, 0x06A8B9BA, 0x4F0CA747, 0x8070B780]

# ---- BankSizes (schema 26, obj 0xDB84788C) ----------------------------------
BANK_OBJ = 0xDB84788C
BUDU_BANK_ROW = (0x4309E344, 6754800, 6754800, 2048, 0x2DF83B87, 2)
RAY_BANK_ROW_OLD = (0x7CA79C8F, 4768224, 4768224, 2048, 0x2DF83B87, 2)
RAY_BANK_ROW_NEW = (0x5AD782C9, 4768224, 4768224, 2048, 0x2DF83B87, 2)

# Stock Flash FM reference tracks for the EBU R128 gate (same 15 tracks measured in baseline).
STOCK_REF_NAMES = [
    "good_4_u", "heat", "electric_feel", "got_your_money", "prove_it_to_you",
    "break_free", "mr_cool", "wanderlust", "disparate_youth", "dare", "lean_on",
    "thats_not_my_name", "be_her", "hot_to_go", "hold_on_were_going_home",
]
STOCK_FLASH_FM_RPF = "C:/unreal_project/jeff_alpha_project/audio.rpf/sfx/core.radiostation.flash_fm.rpf"
STOCK_REF_15 = [(n, f"{STOCK_FLASH_FM_RPF}/{n}.awc") for n in STOCK_REF_NAMES]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def build_music_only_class31(subref_row: int = STOCK_WEIGHT_SUBREF_ROW,
                             cat_row: int = MUSIC_CAT_ROW) -> bytes:
    """20-byte class-31 program: 1 entry (cat_row), 1 weight subref (subref_row).

    Byte-layout identical to stock class-31 ext[11091] (0x0361AF68):
      1f aa aa aa aa 01 00 00 | cat_row u32 | 01 00 00 00 | subref_row u32
    """
    b = bytearray(20)
    b[0] = 0x1F
    b[1:5] = b"\xaa\xaa\xaa\xaa"
    b[5] = C31_ENTRY_COUNT
    struct.pack_into("<I", b, 8, cat_row)
    b[12] = C31_SUBREF_COUNT
    struct.pack_into("<I", b, 16, subref_row)
    return bytes(b)


def build_music_only_class30(c31_row: int) -> bytes:
    """96-byte class-30 program map: default (+8) and all 10 pairs -> class-31 c31_row, cat=178."""
    b = bytearray(C30_SIZE)
    b[0] = 0x1E
    b[1:5] = b"\xaa\xaa\xaa\xaa"
    struct.pack_into("<I", b, 8, c31_row)
    struct.pack_into("<I", b, 12, C30_PAIR_COUNT)
    for i in range(C30_PAIR_COUNT):
        struct.pack_into("<II", b, 0x10 + 8 * i, MUSIC_CAT_ROW, c31_row)
    return bytes(b)


def station_program_entries(m: na.Meta, station_hash: int = OUR_STATION,
                            active_cat_row: int | None = None) -> dict:
    """Static model of category_select (0x1CB250) class-30 selection + weighted_list entries.

    Resolves cls16+0x18 -> class-30, picks pair program for active_cat_row (if matched among
    u32 +0x10+8i) else default u32 +8, then decodes that class-31's entries and subref rows.
    Returns rows and resolved hashes so callers can verify hashes/classes via m.ext.
    """
    st = m.objects[m.by_hash[station_hash]]
    c30_row = na.u32(m.data, st.off + 0x18)
    c30_obj = m.objects[m.by_hash[m.ext[c30_row][0]]]
    b30 = m.obj_bytes(c30_obj)
    default_row = na.u32(m.data, c30_obj.off + 8)
    count = b30[0xC]
    pairs = [struct.unpack_from("<II", m.data, c30_obj.off + 0x10 + 8 * i) for i in range(count)]
    chosen_row = default_row
    matched = False
    if active_cat_row is not None:
        for cat_r, prog_r in pairs:
            if cat_r == active_cat_row:
                chosen_row = prog_r
                matched = True
                break
    c31_obj = m.objects[m.by_hash[m.ext[chosen_row][0]]]
    b31 = m.obj_bytes(c31_obj)
    n_entries = b31[5]
    entries = []
    pos = 8
    for _ in range(n_entries):
        cat_r = na.u32(m.data, c31_obj.off + pos)
        nsub = m.data[c31_obj.off + pos + 4]
        sub_rows = [na.u32(m.data, c31_obj.off + pos + 8 + 4 * j) for j in range(nsub)]
        entries.append({
            "cat_row": cat_r,
            "cat_hash": f"0x{m.ext[cat_r][0]:08x}",
            "subref_rows": sub_rows,
            "subref_hashes": [f"0x{m.ext[r][0]:08x}" for r in sub_rows],
        })
        span = 8 + 4 * nsub if nsub > 0 else 5
        pos = (pos + span + 3) & ~3
    return {
        "cls16_plus18_row": c30_row,
        "cls30_hash": f"0x{c30_obj.hash:08x}",
        "cls30_default_row": default_row,
        "active_cat_row": active_cat_row,
        "pair_matched": matched,
        "chosen_c31_row": chosen_row,
        "c31_hash": f"0x{c31_obj.hash:08x}",
        "c31_cls": c31_obj.cls,
        "entries": entries,
    }


def patch_music(raw: bytes) -> tuple[bytes, dict]:
    """Repoint our station +0x18 to new class-30, append class-31 + class-30, update ext/relocs."""
    if na.joaat("konchelga_music_only_program") != OUR_C31_HASH:
        raise na.NativeError("OUR_C31_HASH constant mismatch")
    if na.joaat("konchelga_music_only_map") != OUR_C30_HASH:
        raise na.NativeError("OUR_C30_HASH constant mismatch")
    m0 = na.Meta(raw, "v0.42.0-music")
    if m0.schema != 86:
        raise na.NativeError(f"music schema {m0.schema}")
    st = m0.objects[m0.by_hash[OUR_STATION]]
    tl = m0.objects[m0.by_hash[OUR_TL]]
    if st.cls != 16 or st.size != 408 or tl.cls != 17:
        raise na.NativeError("station/TL shape changed")
    if na.u32(m0.data, st.off + 0x18) != STOCK_CLASS30_ROW or m0.ext[STOCK_CLASS30_ROW] != (STOCK_CLASS30_HASH, 4):
        raise na.NativeError("station +0x18 is not stock class-30 0x230ACF1D (row 10341)")
    if (8 + st.off + 0x18) not in set(m0.ext_rel):
        raise na.NativeError("station +0x18 relocation missing in v0.42.0 source")
    if m0.ext[MUSIC_CAT_ROW] != (MUSIC_CAT_HASH, 4):
        raise na.NativeError("ext[178] is not the music category 0x2BE42A81")
    if m0.objects[m0.by_hash[MUSIC_CAT_HASH]].cls != 28:
        raise na.NativeError("music category 0x2BE42A81 is not class 28")
    if m0.ext[NEWS_CAT_ROW][0] != NEWS_CAT_HASH:
        raise na.NativeError("news category row 8870 no longer resolves to 0xF2E0DEB8")
    # v0.42.0 class-16 slots/pairs stay untouched (read-back asserted below too).
    for i in range(SLOT_COUNT):
        ref, nxt, cond = struct.unpack_from("<III", m0.data, st.off + 0x40 + 12 * i)
        if (ref, nxt, cond) != (OUR_TL_ROW, 0xFFFFFFFF, 0):
            raise na.NativeError(f"v0.42.0 slot {i} not (our TL, FFFFFFFF, 0)")
    for i in range(PAIR_COUNT):
        pair = struct.unpack_from("<II", m0.data, st.off + 0x128 + 8 * i)
        if pair != (MUSIC_CAT_ROW, MUSIC_WRAP_ROW):
            raise na.NativeError(f"v0.42.0 pair {i} not (178, 10361)")
    # Template class-31 (ext[11091]) and weight subref (ext[11099]) provenance.
    t_obj = m0.objects[m0.by_hash[m0.ext[STOCK_TEMPLATE_C31_ROW][0]]]
    if m0.ext[STOCK_TEMPLATE_C31_ROW][0] != STOCK_TEMPLATE_C31_HASH or t_obj.cls != 31:
        raise na.NativeError("stock template class-31 0x0361AF68 changed")
    c31_bytes = build_music_only_class31()
    if c31_bytes != m0.obj_bytes(t_obj):
        raise na.NativeError("class-31 clone is not byte-identical to stock template 0x0361AF68")
    w_obj = m0.objects[m0.by_hash[m0.ext[STOCK_WEIGHT_SUBREF_ROW][0]]]
    wb = m0.obj_bytes(w_obj)
    if (m0.ext[STOCK_WEIGHT_SUBREF_ROW][0], w_obj.cls, w_obj.size) != (STOCK_WEIGHT_SUBREF_HASH, 33, 12):
        raise na.NativeError("weight subref object shape changed")
    w_val = struct.unpack_from("<f", wb, 8)[0]
    if (wb[1] & 3) != 0 or w_val != 1.0 or struct.pack("<f", w_val) == struct.pack("<f", -1.0):
        raise na.NativeError(f"weight subref is not neutral 1.0 multiplier: byte1={wb[1]:#x} val={w_val}")

    c31_row = len(m0.ext)
    c30_row = len(m0.ext) + 1
    c31_off = m0.data_len
    c30_off = m0.data_len + C31_SIZE
    c30_bytes = build_music_only_class30(c31_row)

    # Header/hash uniqueness checks.
    if OUR_C31_HASH in m0.by_hash or OUR_C30_HASH in m0.by_hash:
        raise na.NativeError("new object hash collides with an existing music object")
    if OUR_C31_HASH in {h for h, _ in m0.ext} or OUR_C30_HASH in {h for h, _ in m0.ext}:
        raise na.NativeError("new object hash collides with an existing ext row hash")

    new_data = bytearray(m0.data)
    struct.pack_into("<I", new_data, st.off + 0x18, c30_row)
    new_data += c31_bytes + c30_bytes
    new_data_b = bytes(new_data)
    new_data_len = len(new_data_b)
    if new_data_len != m0.data_len + 116:
        raise na.NativeError("unexpected new data_len")

    sort_key = m0.index_sort_key()
    new_index = sorted(m0.index + [(OUR_C31_HASH, c31_off), (OUR_C30_HASH, c30_off)],
                       key=lambda t: sort_key(t[0]))
    new_ext = m0.ext + [(OUR_C31_HASH, 4), (OUR_C30_HASH, 4)]
    added_rel = [8 + c31_off + d for d in C31_REL_DATA_OFF] + [
        8 + c30_off + d for d in C30_REL_DATA_OFF]
    new_ext_rel = sorted(m0.ext_rel + added_rel)
    if Counter(new_ext_rel) != Counter(m0.ext_rel) + Counter(added_rel):
        raise na.NativeError("ext_rel accounting mismatch")
    if len(added_rel) != 23:
        raise na.NativeError(f"expected 23 new relocations, got {len(added_rel)}")

    tail = (
        b"".join(m0.tables)
        + struct.pack("<I", len(new_index))
        + b"".join(struct.pack("<II", h, off) for h, off in new_index)
        + b"".join(m0.sections)
        + struct.pack("<I", len(new_ext))
        + b"".join(struct.pack("<II", h, k) for h, k in new_ext)
        + struct.pack("<I", len(new_ext_rel))
        + b"".join(struct.pack("<I", r) for r in new_ext_rel)
    )
    out_b = struct.pack("<II", 86, new_data_len) + new_data_b + tail

    # --- fail-closed read-back ------------------------------------------------
    if len(out_b) != len(raw) + 240:
        raise na.NativeError(f"unexpected file delta {len(out_b) - len(raw)} != 240")
    m1 = na.Meta(out_b, "v0.43.0-music")
    if (m1.schema, m1.data_len) != (86, new_data_len):
        raise na.NativeError("music header read-back failed")
    if m1.tables != m0.tables or m1.sections != m0.sections:
        raise na.NativeError("music tables/sections changed")
    if m1.ext[:len(m0.ext)] != m0.ext or m1.ext[len(m0.ext):] != [(OUR_C31_HASH, 4), (OUR_C30_HASH, 4)]:
        raise na.NativeError("music ext table append mismatch")
    if m1.ext_rel != sorted(m1.ext_rel) or m1.ext_rel != new_ext_rel:
        raise na.NativeError("music ext_rel not sorted or mismatched")
    if m1.index != new_index or Counter(m1.ext_rel) != Counter(m0.ext_rel) + Counter(added_rel):
        raise na.NativeError("music index / ext_rel multiset mismatch")
    # Every pre-existing object keeps identical hash/off/size/bytes, except station +0x18.
    m1_by_hash = {o.hash: o for o in m1.objects}
    if len(m1.objects) != len(m0.objects) + 2:
        raise na.NativeError("object count delta != 2")
    for o0 in m0.objects:
        o1 = m1_by_hash[o0.hash]
        if (o1.off, o1.size, o1.cls) != (o0.off, o0.size, o0.cls):
            raise na.NativeError(f"existing object header moved: 0x{o0.hash:08x}")
        b0, b1 = m0.obj_bytes(o0), m1.obj_bytes(o1)
        if o0.hash == OUR_STATION:
            if b1[:0x18] != b0[:0x18] or b1[0x1C:] != b0[0x1C:]:
                raise na.NativeError("station bytes outside +0x18 changed")
        elif b0 != b1:
            raise na.NativeError(f"existing object bytes changed: 0x{o0.hash:08x}")

    o31 = m1.objects[m1.by_hash[OUR_C31_HASH]]
    o30 = m1.objects[m1.by_hash[OUR_C30_HASH]]
    if (o31.cls, o31.size, o31.off % 4) != (31, C31_SIZE, 0):
        raise na.NativeError("new class-31 header misaligned/wrong")
    if (o30.cls, o30.size, o30.off % 4) != (30, C30_SIZE, 0):
        raise na.NativeError("new class-30 header misaligned/wrong")
    if m1.obj_bytes(o31) != c31_bytes or m1.obj_bytes(o30) != c30_bytes:
        raise na.NativeError("appended object bytes read-back mismatch")
    for obj, doffs in ((o31, C31_REL_DATA_OFF), (o30, C30_REL_DATA_OFF)):
        rel_have = {r - (8 + obj.off) for r in m1.ext_rel if 8 + obj.off <= r < 8 + obj.off + obj.size}
        if rel_have != set(doffs):
            raise na.NativeError(f"relocations mismatch for 0x{obj.hash:08x}: {sorted(rel_have)}")
    if (8 + st.off + 0x18) not in set(m1.ext_rel) or na.u32(m1.data, st.off + 0x18) != c30_row:
        raise na.NativeError("station +0x18 read-back failed")
    if m1.ext[na.u32(m1.data, o30.off + 8)] != (OUR_C31_HASH, 4):
        raise na.NativeError("class-30 default does not point to our class-31")

    # Simulate category_select over all class-30 pair categories + stock news + music + None.
    probe_cats = sorted({None, 178, 9049, 10272, 10270, 8870, 9276, 10362, 10363, 9766, 9768},
                        key=lambda x: (-1 if x is None else x))
    sim_results = []
    for cat_r in probe_cats:
        sim = station_program_entries(m1, OUR_STATION, cat_r)
        if sim["chosen_c31_row"] != c31_row or sim["c31_cls"] != 31:
            raise na.NativeError(f"sim category_select failed for {cat_r}: {sim}")
        if len(sim["entries"]) != 1:
            raise na.NativeError("class-31 yielded != 1 entry")
        ent = sim["entries"][0]
        if ent["cat_row"] != MUSIC_CAT_ROW or ent["cat_hash"] != f"0x{MUSIC_CAT_HASH:08x}":
            raise na.NativeError(f"class-31 entry is not music category: {ent}")
        if ent["subref_rows"] != [STOCK_WEIGHT_SUBREF_ROW]:
            raise na.NativeError("class-31 subref is not the neutral 1.0 weight")
        sim_results.append(sim)
    # Verify news ext row 8870 never appears as a candidate category.
    if any(s["entries"][0]["cat_row"] == NEWS_CAT_ROW for s in sim_results):
        raise na.NativeError("news category leaked into simulated candidates")

    info = dict(
        station=f"0x{OUR_STATION:08x}",
        cls16_plus18_before_row=STOCK_CLASS30_ROW,
        cls16_plus18_after_row=c30_row,
        cls30_hash=f"0x{OUR_C30_HASH:08x}", cls30_row=c30_row, cls30_size=C30_SIZE,
        cls30_data_off=c30_off, cls30_pairs=[[MUSIC_CAT_ROW, c31_row]] * C30_PAIR_COUNT,
        cls30_default_row=c31_row,
        cls31_hash=f"0x{OUR_C31_HASH:08x}", cls31_row=c31_row, cls31_size=C31_SIZE,
        cls31_data_off=c31_off, cls31_template="stock ext[11091] 0x0361af68 byte-clone",
        cls31_entry={"cat_row": MUSIC_CAT_ROW, "cat_hash": f"0x{MUSIC_CAT_HASH:08x}",
                     "subref_row": STOCK_WEIGHT_SUBREF_ROW,
                     "subref_hash": f"0x{STOCK_WEIGHT_SUBREF_HASH:08x}", "weight": w_val},
        ext_rows_before=len(m0.ext), ext_rows_after=len(m1.ext),
        reloc_entries_before=len(m0.ext_rel), reloc_entries_after=len(m1.ext_rel),
        reloc_entries_added=len(added_rel), station_plus18_relocated=True,
        slots_unchanged_from_v0420=SLOT_COUNT, pairs_unchanged_from_v0420=PAIR_COUNT,
        file_bytes_before=len(raw), file_bytes_after=len(out_b),
        simulated_active_categories=[("None" if c is None else c) for c in probe_cats],
        simulated_candidate_cat_hashes=sorted({s["entries"][0]["cat_hash"] for s in sim_results}),
        news_candidate_count=0,
        music_sha256_before=sha(raw), music_sha256_after=sha(out_b),
    )
    return out_b, info


def _decode_t1(enc: bytes) -> bytes:
    return codec.words_to_bytes(codec.decode_words(codec.bytes_to_words(enc), T1_CODEC_KEY))


def _encode_t1(dec: bytes) -> bytes:
    return codec.words_to_bytes(codec.encode_words(codec.bytes_to_words(dec), T1_CODEC_KEY))


def patch_sounds(raw: bytes) -> tuple[bytes, dict]:
    """Leaf 0x70AF47E1 container key + table1 name 4991 replaced in place (count 4992 kept)."""
    m0 = na.Meta(raw, "v0.42.0-sounds")
    if m0.schema != na.SCHEMA_SOUNDS:
        raise na.NativeError("not a sounds audMetadata")
    q = 8 + m0.data_len
    len0, count0 = struct.unpack_from("<II", raw, q)
    q2 = q + 4 + len0
    len1, count1 = struct.unpack_from("<II", raw, q2)
    index_at = q2 + 4 + len1
    if (len0, count0) != (T0_LEN, T0_COUNT) or index_at != m0.index_at:
        raise na.NativeError("table0/index_at mismatch")
    if (len1, count1) != (T1_LEN_OLD, T1_COUNT_OLD):
        raise na.NativeError(f"table1 header mismatch: {len1}/{count1}")
    enc = raw[q2 + 8:index_at]
    if len(enc) != T1_PAYLOAD_OLD:
        raise na.NativeError(f"encoded table1 payload {len(enc)} != {T1_PAYLOAD_OLD}")
    dec = _decode_t1(enc)
    if len(dec) != T1_PAYLOAD_OLD:
        raise na.NativeError("decoded table1 length")
    offs = list(struct.unpack_from("<%dI" % T1_COUNT_OLD, dec, 0))
    strings = dec[T1_COUNT_OLD * 4:]
    if len(strings) != T1_STRINGS_OLD or any(offs[i] >= offs[i + 1] for i in range(T1_COUNT_OLD - 1)):
        raise na.NativeError("old offsets/strings malformed")
    old_last3 = (offs[4990], offs[4991], len(strings))
    if old_last3 != T1_OFFS_LAST3_OLD:
        raise na.NativeError(f"tail offsets {old_last3}")
    slot4990 = strings[offs[4990]:offs[4991]]
    slot4991 = strings[offs[4991]:]
    if slot4990.split(b"\x00", 1)[0] != T1_BUDU_NAME or slot4990[len(T1_BUDU_NAME):].strip(b"\x00"):
        raise na.NativeError("name 4990 is not budu_tvoim_pesikom")
    if slot4991.split(b"\x00", 1)[0] != T1_OLD_RAY_NAME or slot4991[len(T1_OLD_RAY_NAME):].strip(b"\x00"):
        raise na.NativeError("name 4991 is not old konchelga_fm rayskiye string")
    if na.joaat(T1_NEW_RAY_NAME.decode("ascii").replace("\\", "/")) != NEW_RAY_CONTAINER:
        raise na.NativeError("new rayskiye name joaat != 0x5AD782C9")
    if OLD_RAY_CONTAINER == NEW_RAY_CONTAINER:
        raise na.NativeError("container keys must differ")

    lf0 = m0.objects[m0.by_hash[RAY_LEAF]]
    lb0 = m0.obj_bytes(lf0)
    if lf0.cls != 12 or lf0.size != 21 or struct.unpack_from("<I", lb0, 2)[0] != OLD_RAY_CONTAINER:
        raise na.NativeError("rayskiye leaf 0x70AF47E1 not in v0.42.0 state")
    if struct.unpack_from("<I", lb0, 6)[0] != 0x08DE8DA2:
        raise na.NativeError("rayskiye leaf wave id changed")

    new_name_b = T1_NEW_RAY_NAME + b"\x00"
    base = offs[4991]
    raw_end = base + len(new_name_b)
    pad = (-raw_end) % 4
    new_strings = strings[:base] + new_name_b + b"\x00" * pad
    new_dec = struct.pack("<%dI" % T1_COUNT_OLD, *offs) + new_strings
    if len(new_dec) % 4 or len(new_strings) != T1_STRINGS_OLD - 4:
        raise na.NativeError(f"new table1 strings size {len(new_strings)} (want {T1_STRINGS_OLD - 4})")
    new_enc = _encode_t1(new_dec)
    if len(new_enc) != len(new_dec) or _decode_t1(new_enc) != new_dec:
        raise na.NativeError("table1 encode round-trip failed")
    new_len1 = 4 + len(new_enc)
    if new_len1 != T1_LEN_OLD - 4:
        raise na.NativeError(f"new len1 {new_len1}")

    # Patch leaf inside data first, then splice table1 (data offsets untouched).
    pre = bytearray(raw)
    struct.pack_into("<I", pre, 8 + lf0.off + 2, NEW_RAY_CONTAINER)
    out_b = bytes(pre[:q2]) + struct.pack("<II", new_len1, count1) + new_enc + raw[index_at:]
    if len(out_b) != len(raw) - 4:
        raise na.NativeError("sounds file delta != -4")

    # --- fail-closed read-back ------------------------------------------------
    if struct.pack("<I", OLD_RAY_CONTAINER) in out_b:
        raise na.NativeError("old container key 0x7CA79C8F still present as raw u32")
    after = na.Meta(out_b, "v0.43.0-sounds")
    if (after.schema, after.data_len) != (m0.schema, m0.data_len):
        raise na.NativeError("sounds header/data_len changed")
    if after.tables[0] != m0.tables[0] or after.index != m0.index or after.tail != m0.tail:
        raise na.NativeError("sounds table0/index/tail changed")
    if after.index_at != m0.index_at - 4:
        raise na.NativeError("sounds index_at shift != -4")
    if struct.unpack_from("<II", out_b, after.index_at - new_len1 - 4) != (new_len1, T1_COUNT_OLD):
        raise na.NativeError("table1 header read-back")
    if [(o.hash, o.off, o.size, o.cls) for o in after.objects] != [
            (o.hash, o.off, o.size, o.cls) for o in m0.objects]:
        raise na.NativeError("sounds object graph changed")
    diff_objs = []
    for o0 in m0.objects:
        o1 = after.objects[after.by_hash[o0.hash]]
        if m0.obj_bytes(o0) != after.obj_bytes(o1):
            diff_objs.append(o0.hash)
    if diff_objs != [RAY_LEAF]:
        raise na.NativeError(f"unexpected sounds objects changed: {[hex(x) for x in diff_objs]}")
    lb1 = after.obj_bytes(after.objects[after.by_hash[RAY_LEAF]])
    if lb1[:2] != lb0[:2] or lb1[6:] != lb0[6:] or struct.unpack_from("<I", lb1, 2)[0] != NEW_RAY_CONTAINER:
        raise na.NativeError("leaf byte diff exceeds [2:6] or key wrong")

    dec2 = _decode_t1(after.tables[1][8:])
    if len(dec2) != len(new_dec):
        raise na.NativeError("decoded table1 length read-back mismatch")
    offs2 = list(struct.unpack_from("<%dI" % T1_COUNT_OLD, dec2, 0))
    strings2 = dec2[T1_COUNT_OLD * 4:]
    if offs2 != offs:
        raise na.NativeError("one or more of the 4992 string offsets changed")
    for i in range(T1_COUNT_OLD - 1):
        end = offs[i + 1]
        if strings2[offs[i]:end] != strings[offs[i]:end]:
            raise na.NativeError(f"string {i} changed unexpectedly")
    tail4991 = strings2[offs2[4991]:]
    if tail4991 != T1_NEW_RAY_NAME + b"\x00" * (len(tail4991) - len(T1_NEW_RAY_NAME)):
        raise na.NativeError("name 4991 read-back mismatch")

    info = dict(
        count_before=T1_COUNT_OLD, count_after=T1_COUNT_OLD, count_unchanged=True,
        all_4992_offsets_unchanged=True,
        old_name_4991=T1_OLD_RAY_NAME.decode("ascii"), new_name=T1_NEW_RAY_NAME.decode("ascii"),
        old_container_hash=f"0x{OLD_RAY_CONTAINER:08x}", new_container_hash=f"0x{NEW_RAY_CONTAINER:08x}",
        name_4991_offset=offs[4991], name_4991_index_hex=f"0x{4991:x}",
        strings_before=T1_STRINGS_OLD, strings_after=len(new_strings),
        payload_before=T1_PAYLOAD_OLD, payload_after=len(new_dec),
        len1_before=T1_LEN_OLD, len1_after=new_len1, byte_delta=-4,
        index_at_before=m0.index_at, index_at_after=after.index_at,
        leaf_hash=f"0x{RAY_LEAF:08x}", leaf_before_hex=lb0.hex(), leaf_after_hex=lb1.hex(),
        leaf_wave_unchanged="0x08de8da2",
        objects_changed=[f"0x{x:08x}" for x in diff_objs],
        old_key_u32_occurrences_after=out_b.count(struct.pack("<I", OLD_RAY_CONTAINER)),
        roundtrip=True, decoded_sha256_after=sha(dec2),
        sounds_sha256_before=sha(raw), sounds_sha256_after=sha(out_b),
    )
    return out_b, info


def patch_bank(raw: bytes) -> tuple[bytes, dict]:
    """Re-key the rayskiye BankSizes row from 0x7CA79C8F to 0x5AD782C9 (size/loaded unchanged)."""
    rows_new_old = b41.find_rows(raw, NEW_RAY_CONTAINER)
    if rows_new_old:
        raise na.NativeError("new key 0x5AD782C9 already present in BankSizes")
    r_budu = b41.find_rows(raw, BUDU_CONTAINER)
    r_ray = b41.find_rows(raw, OLD_RAY_CONTAINER)
    if r_budu != [(317140, BUDU_BANK_ROW)] or r_ray != [(317164, RAY_BANK_ROW_OLD)]:
        raise na.NativeError(f"BankSizes rows unexpected: budu={r_budu} ray={r_ray}")
    at = r_ray[0][0]
    out = bytearray(raw)
    struct.pack_into("<I", out, at, NEW_RAY_CONTAINER)
    out_b = bytes(out)
    diffs = [i for i in range(len(raw)) if raw[i] != out_b[i]]
    allowed = {at + k for k in range(4)}
    if not diffs or not set(diffs) <= allowed:
        raise na.NativeError(f"unexpected BankSizes diff {diffs[:20]}")
    if b41.find_rows(out_b, OLD_RAY_CONTAINER) != []:
        raise na.NativeError("old rayskiye key still in BankSizes")
    if b41.find_rows(out_b, NEW_RAY_CONTAINER) != [(at, RAY_BANK_ROW_NEW)]:
        raise na.NativeError("new rayskiye BankSizes row read-back failed")
    if b41.find_rows(out_b, BUDU_CONTAINER) != [(317140, BUDU_BANK_ROW)]:
        raise na.NativeError("budu BankSizes row changed")
    before, after = na.Meta(raw, "v0.42.0-bank"), na.Meta(out_b, "v0.43.0-bank")
    if (before.schema, before.index, before.tail) != (after.schema, after.index, after.tail):
        raise na.NativeError("BankSizes header/index/tail changed")
    if [(o.hash, o.off, o.size, o.cls) for o in before.objects] != [
            (o.hash, o.off, o.size, o.cls) for o in after.objects]:
        raise na.NativeError("BankSizes object graph changed")
    obj = after.objects[after.by_hash[BANK_OBJ]]
    info = dict(
        rows=(obj.size - 12) // 24, diff_bytes=len(diffs), diff_range=[at, at + 4],
        key_before=f"0x{OLD_RAY_CONTAINER:08x}", key_after=f"0x{NEW_RAY_CONTAINER:08x}",
        row_after=[hex(x) for x in RAY_BANK_ROW_NEW],
        budu_row_offset=317140, budu_row_unchanged=True,
        bank_sha256_before=sha(raw), bank_sha256_after=sha(out_b),
    )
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
    want_blocks = 13 if rel == AWC_BUDU else 10
    if (info["cid"], info["ns"], info["packets"], info["blocks"], len(info["markers"])) != (
            want_cid, want_ns, want_pk, want_blocks, 21):
        raise na.NativeError(f"asset {AWC_SRC[rel].name}: header keys changed "
                             f"{info['cid']:#x}/{info['ns']}/{info['packets']}/{info['blocks']}")
    return {k: info[k] for k in ("packets", "min", "max", "over_gate", "unique", "pages",
                                 "pages_first_over_gate", "pages_first_max", "blocks", "ns", "cid")}


def run_loudness_gate(stage: Path, loud_dir: Path, vicerpf: Path = VICERPF,
                      game_exe: Path = GAME_EXE, ffmpeg: Path = lm.FFMPEG,
                      target_tol_lu: float = 0.3, tp_ceiling_db: float = -1.0) -> dict:
    """Measure 15 stock Flash FM tracks + both staged AWCs end-to-end and enforce the target."""
    if not vicerpf.is_file() or not game_exe.is_file() or not ffmpeg.is_file():
        raise na.NativeError(f"loudness tools missing: vicerpf={vicerpf.is_file()} "
                             f"exe={game_exe.is_file()} ffmpeg={ffmpeg.is_file()}")
    stock_ref = lm.stock_reference(STOCK_REF_15, vicerpf, game_exe, loud_dir / "stock", ffmpeg=ffmpeg)
    target_i = stock_ref["stock_I_median"]
    after = {}
    for rel, tag in ((AWC_BUDU, "budu"), (AWC_RAY, "rayskiye")):
        m = lm.measure_awc_file(stage / rel, loud_dir / "ours", vicerpf, game_exe, ffmpeg=ffmpeg)
        if not m.get("wrapper_bytes_verified"):
            raise na.NativeError(f"loudness wrapper bytes not verified for {rel}")
        if abs(m["I"] - target_i) > target_tol_lu:
            raise na.NativeError(f"{tag} loudness I={m['I']} LUFS outside stock median "
                                 f"{target_i} +/- {target_tol_lu} LU")
        if m["TP"] > tp_ceiling_db:
            raise na.NativeError(f"{tag} true peak {m['TP']} dBTP exceeds ceiling {tp_ceiling_db} dBTP")
        after[rel] = {**m, "I_delta_vs_stock_median": round(m["I"] - target_i, 3),
                      "delta_vs_v0420_lu": round(m["I"] - BEFORE_LOUDNESS_V0420[rel]["I"], 3),
                      "gain_db_applied_in_encode": GAIN_DB_APPLIED[rel]}
    return dict(
        method="vicerpf convert --wav (16-bit 48 kHz) -> ffmpeg ebur128=peak=true; staged AWCs wrapped "
               "into throwaway appdata0.rpf copy in work/ with vicerpf add + cat SHA-256 byte proof",
        target=dict(stock_I_median=target_i, tolerance_lu=target_tol_lu,
                    tp_ceiling_dbtp=tp_ceiling_db),
        stock_reference=stock_ref,
        before_v0420=BEFORE_LOUDNESS_V0420,
        after_v0430=after,
        pass_=True,
    )


def _remove_empty_parents(root: Path, rel_file: str) -> None:
    p = (root / rel_file).parent
    root_r = root.resolve()
    while p.resolve() != root_r and root_r in p.resolve().parents:
        try:
            p.rmdir()
        except OSError:
            break
        p = p.parent


def build(src: Path, dst: Path, report_loudness_dir: Path | None = None,
          run_loudness: bool = True) -> dict:
    src, dst = src.resolve(), dst.resolve()
    if dst.exists():
        raise na.NativeError(f"output already exists: {dst}")
    if WORK not in dst.parents:
        raise na.NativeError("output must be under work/")
    raw_bank = (src / BANK).read_bytes()
    raw_sounds = (src / SOUNDS).read_bytes()
    raw_music = (src / MUSIC).read_bytes()
    if sha(raw_bank) != SRC_BANK_SHA or sha(raw_sounds) != SRC_SOUNDS_SHA or sha(raw_music) != SRC_MUSIC_SHA:
        raise na.NativeError("source staging is not the verified v0.42.0 metadata tree")
    raw_pack = (src / PACKLIST_REL).read_bytes()
    if sha(raw_pack) != SRC_PACKLIST_SHA:
        raise na.NativeError("source packlist_rel.txt is not the v0.42.0 override")
    manifest = json.loads((src / MAN).read_text(encoding="utf-8-sig"))
    if manifest.get("version") != SRC_VERSION:
        raise na.NativeError(f"manifest version {manifest.get('version')} != {SRC_VERSION}")
    for rel, expect in SRC_OLD_AWC_SHA.items():
        if sha((src / rel).read_bytes()) != expect:
            raise na.NativeError(f"source {rel} is not the verified v0.42.0 AWC")
    if AWC_RAY in [p.relative_to(src).as_posix() for p in src.rglob("*") if p.is_file()]:
        raise na.NativeError("new rayskiye path unexpectedly already in v0.42.0 source")

    packets = {rel: check_awc(rel) for rel in NEW_AWC_SHA}
    new_music, music_info = patch_music(raw_music)
    new_sounds, t1_info = patch_sounds(raw_sounds)
    new_bank, bank_info = patch_bank(raw_bank)

    before_tree = b41.tree(src)
    before_files_manifest = sorted(k for k in before_tree if k != MAN)
    if sorted(manifest["files"]) != before_files_manifest:
        raise na.NativeError("source manifest files list does not match v0.42.0 staging tree")

    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        stage = Path(tmp) / "copy"
        shutil.copytree(src, stage)
        (stage / MUSIC).write_bytes(new_music)
        (stage / SOUNDS).write_bytes(new_sounds)
        (stage / BANK).write_bytes(new_bank)
        # Relocate rayskiye into existing flash_fm bank; drop phantom path + packlist override.
        (stage / AWC_BUDU).write_bytes(AWC_SRC[AWC_BUDU].read_bytes())
        (stage / AWC_RAY).parent.mkdir(parents=True, exist_ok=True)
        (stage / AWC_RAY).write_bytes(AWC_SRC[AWC_RAY].read_bytes())
        (stage / OLD_AWC_RAY).unlink()
        (stage / PACKLIST_REL).unlink()
        _remove_empty_parents(stage, OLD_AWC_RAY)

        manifest["version"] = DST_VERSION
        manifest["description"] = (
            "POSHLAYA MOLLY / session 111 / run 57: v0.42.0 + (1) music-only scheduler program: "
            "our class-16 0xEC536D31 +0x18 -> new class-30 0xEB1CEDD0 (ext row 98224; default and all "
            "10 pairs -> new class-31 0x08316417 ext row 98223, byte-clone of stock 0x0361AF68 with "
            "single entry music category 0x2BE42A81 row 178 and 1.0f weight subref row 11099); stops "
            "weighted_list enumerating news 0xF2E0DEB8 from stock class-31 default; stock objects "
            "untouched. (2) rayskiye_tsvety AWC moved into existing bank archive "
            "core.radiostation.flash_fm.rpf (was orphaned at audio.rpf top level), table1 name 4991 "
            "-> Core.RadioStation.flash_fm\\rayskiye_tsvety (joaat 0x5AD782C9, count 4992 unchanged), "
            "leaf 0x70AF47E1 container and BankSizes key 0x7CA79C8F -> 0x5AD782C9 (size 4768224); "
            "phantom konchelga_fm path and packlist_rel.txt override removed (stock packlist restored). "
            "(3) Loudness normalized to measured stock Flash FM median (-10.3 LUFS): gain -3.8 dB "
            "(budu) / -3.4 dB (rayskiye), Opus CBR 256k/20 ms (640 B packets), cid/ns/markers/AWC "
            "sizes unchanged."
        )
        new_files_list = sorted(k for k in b41.tree(stage) if k != MAN)
        manifest["files"] = new_files_list
        (stage / MAN).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        loud_info = None
        if run_loudness:
            ldir = report_loudness_dir or (WORK / "build" / "loudness_gate")
            loud_info = run_loudness_gate(stage, ldir)

        after_tree = b41.tree(stage)
        common = set(before_tree) & set(after_tree)
        changed = sorted(k for k in common if before_tree[k] != after_tree[k])
        added = sorted(set(after_tree) - set(before_tree))
        removed = sorted(set(before_tree) - set(after_tree))
        want_changed = sorted([BANK, SOUNDS, MUSIC, AWC_BUDU, MAN])
        want_added = [AWC_RAY]
        want_removed = sorted([OLD_AWC_RAY, PACKLIST_REL])
        if changed != want_changed or added != want_added or removed != want_removed:
            raise na.NativeError(f"unexpected tree diff: changed={changed} added={added} removed={removed}")
        for rel, expect in NEW_AWC_SHA.items():
            if after_tree.get(rel) != expect:
                raise na.NativeError(f"staged {rel} sha mismatch after copy")
        if sorted(manifest["files"]) != sorted(k for k in after_tree if k != MAN):
            raise na.NativeError("final manifest files list != staged tree files")
        stage.rename(dst)

    return dict(
        status="STAGED_ONLY", src=str(src), dst=str(dst), version=DST_VERSION,
        changed=changed, added=added, removed=removed, files=len(after_tree),
        manifest_files_count=len(manifest["files"]),
        readback="PASS", tree_readback="PASS",
        gate={"function": "FUN_144e64710", "limit_bytes": GATE_LIMIT,
              "criterion": "payload len < 0x281  <=>  len <= 640; CBR 256k/20ms payload = 640"},
        awc_packets=packets, awc_bytes={k: NEW_AWC_BYTES[k] for k in NEW_AWC_BYTES},
        awc_sha256=NEW_AWC_SHA, src_old_awc_sha256=SRC_OLD_AWC_SHA,
        source_mp3_sha256=SOURCE_MP3_SHA256,
        music=music_info, sounds=t1_info, bank=bank_info, loudness=loud_info,
        packaging=dict(
            rayskiye_new_staging_rel=AWC_RAY, rayskiye_old_removed_rel=OLD_AWC_RAY,
            packlist_override_removed=PACKLIST_REL, stock_packlist_sha256=STOCK_PACKLIST_SHA,
            expected_post_install_flash_fm_entries=171,
            expected_post_install_top_level_audio_entries=103,
        ),
        one_variable_notes=[
            "program (RE fix for run56 news): cls16 +0x18 10341 -> our class-30 row 98224 "
            "(0xEB1CEDD0) -> our class-31 row 98223 (0x08316417, only music cat 178 + 1.0f weight); "
            "v0.42.0 class-16 slots/pairs left untouched",
            "rayskiye packaging: AWC moved from phantom konchelga_fm.rpf (landed at audio.rpf root "
            "as e03bf3d2440c477d in run56) into flash_fm.rpf; table1[4991], leaf container, "
            "BankSizes key -> 0x5AD782C9; packlist_rel.txt override dropped",
            "loudness: both AWCs re-encoded from source MP3 with gain -3.8/-3.4 dB to stock median "
            "-10.3 LUFS (was -6.5/-6.9 LUFS); packet count, ns, cid, markers, sizes unchanged",
        ],
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, required=True, help="source staging directory (local-only)")
    ap.add_argument("--dst", type=Path, default=WORK / "build" / "staging-v0.43.0")
    ap.add_argument("--report", type=Path, default=WORK / "build" / "build-v0.43.0-report.json")
    a = ap.parse_args()
    info = build(a.src, a.dst)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"STAGED {info['dst']} v{info['version']}")
    print(f"  changed: {info['changed']}")
    print(f"  added:   {info['added']}")
    print(f"  removed: {info['removed']}")
    print(f"report: {a.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
