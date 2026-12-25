#!/usr/bin/env python3
"""Build v0.46.0 for run 60 (session 116): 3-track pilot (budu, rayskiye, beamer_boy) + flags_byte=3.

Built on top of a local verified v0.45.0 staging (--src; requires local beamer_boy.awc asset,
not stored in git). Historical builder; also imported as a helper module by editor_build.py. Stock stations and
shared stock objects are NOT modified; only our own objects/tables change. Data-only, native engine.

1. MUSIC (`music_common`, schema 86, 721304c4e3b39fd6):
   - TL 0x0F1BFFD1 (class-17 direct array, 200 B, already room for 3 rows): +0x48 count 2 -> 3 and
     row 3 at +0x54 = ext row 98228 -> new class-15 track 0x2852675A (`konchelga_fm_track_beamer_boy`).
     Order stays 1 budu (98219) -> 2 rayskiye (98220) -> 3 beamer (98228).
   - New appended objects (368 B at data 0x6D13C8, all 4-byte aligned):
       * class-7 tag object 0xE53E38CB (text "POSHLAYA MOLLY", 76 B) for rayskiye;
       * class-7 tag object 0x95E3B5A7 (text "POSHLAYA MOLLY", 76 B) for beamer;
       * class-12 title 0xB417AB3E = joaat("BEAMER BOY"), 108 B, tag pointer +0x64 = ext row 98227;
       * class-15 track 0x2852675A, 20 B: +0x0C -> ext 98225 (class-8 0x575808A4, kind 2),
         +0x10 -> ext 98226 (title 0xB417AB3E, kind 4);
       * class-19 RTT_575808A4 = 0xC5EC0C89: {count 1, ms_pos 1, trackid 1006};
       * class-19 RTB_575808A4 = 0x6CA04A1D: 7 cue entries = make_awc.cue_grid(180093.979 ms), identical
         to the beat markers of beamer_boy.awc (1810/25938/56643/80773/123748/136044/179416 ms).
   - Tag split (RE O1 addendum 2): budu title 0x7D90A808 keeps ext row 98212 -> 0x2EEBD017; rayskiye
     title 0x3AB8B6E1 ext row 98213 is repointed 0x2EEBD017 -> new 0xE53E38CB; beamer title gets its
     own 0x95E3B5A7 via ext row 98227. The tag filter compares pointers, so all three tracks now have
     distinct tag objects (text unchanged "POSHLAYA MOLLY").
   - flags_byte 2 -> 3 at our class-16 0xEC536D31 +0x184 (3rd inline table record C[0] {178, 64, flags}):
     bit 1 = random first track on empty history (0x1BE0D70), bit 0 = sequential list[(i+1)%N] after the
     last played track (0xF3D4F0 -> 0x245E880 sequential path, bypassing track_select).
   - ext: 4 new rows appended (98225 sound kind 2, 98226 title kind 4, 98227 tag kind 4, 98228 track
     kind 4); ext row 98213 hash changed in place (only title_ray +0x64 uses it).
   - ext_rel: +4 file offsets (TL +0x54, beamer title +0x64, beamer track +0x0C/+0x10); sorted.
   - Everything else (all 86 728 old objects except station +0x184 and TL +0x48/+0x54, tables,
     sections, all other ext/ext_rel rows) is byte-identical.

2. SOUNDS (`sounds_common`, schema 166, eea904bacae41bbe):
   - Appended class-8 0x575808A4 (`konchelga_fm_sound_beamer_boy`, 25 B, duration 180094 ms, sref row
     198195) + class-12 leaf 0x42B453EF (`...__wave`, 21 B, container key 0xB1FA7D86 =
     joaat("core.radiostation.flash_fm/beamer_boy"), wave key 0x1C520DDD = joaat("beamer_boy") =
     AWC cid, shared def rows 177187/177188) at data 0x922ECB..0x922EF9 (+46 B).
   - sref: +1 row 198195 = (0x42B453EF, 2) (198195 -> 198196).
   - section 1 (leaf.bank container relocation file offsets): +0x922EEE (leaf +2) appended, count
     51815 -> 51816 -> runtime bank id 4992 (0x1380) for 0xB1FA7D86, all existing ids 0..4991 kept.
   - ext_rel: +3 file offsets 0x922EE8 (class-8 +0x15), 0x922EF9 (leaf +13), 0x922EFD (leaf +17);
     363168 -> 363171.
   - table 1 names: count 4992 -> 4993, append "Core.RadioStation.flash_fm\\beamer_boy" + NUL padded
     to 40 B; payload 250844 -> 250888 (+44 B, word-aligned), re-encoded with the recovered codec.

3. BANK SIZES (`85428c98e5b4a8a6`, schema 26, obj 0xDB84788C class 27):
   - Append row 5957 = (0xB1FA7D86, 6195696, 6195696, 2048, 0x2DF83B87, 2) at the end of the rows
     (object size 142980 -> 143004, header count 5957 -> 5958); the object sits in the middle of data,
     so all following object offsets/index entries shift by +24 B (tables/tail unchanged).

4. AWC: copy `mods/konchelga_radio/assets/audio/beamer_boy.awc` (6 195 696 B, sha e4dc94a7...c519)
   to `audio.rpf/sfx/core.radiostation.flash_fm.rpf/beamer_boy.awc` (proven flash_fm host).

5. LABELS (13 locales): add global key 0xB417AB3E = "Beamer Boy" (title object hash), trackid keys
   0x3A9C04A7 = joaat("1006S") -> "Beamer Boy" and 0x479B9EAA = joaat("1006A") -> "POSHLAYA MOLLY"
   to trackid.zldbmt.json (1707 -> 1709 keys, all stock 1703 + old 4 kept) and the same 3 keys to
   global.zldbmt.json.

Usage:
  python build_v0460.py --src <local-staging-v0.45.0>
                        [--dst work/build/staging-v0.46.0]
                        [--report work/build/build-v0.46.0-report.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO = MOD.parents[1]
WORK = REPO / "work"
sys.path.insert(0, str(HERE))
import build_v0410 as b41  # noqa: E402
import build_v0430 as b43  # noqa: E402
import build_v0440 as b44  # noqa: E402
import build_v0450 as b45  # noqa: E402
import make_awc as ma  # noqa: E402
import native_author as na  # noqa: E402

SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
BANK_SIZES = "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"
AWC_BUDU = "audio.rpf/sfx/core.radiostation.flash_fm.rpf/budu_tvoim_pesikom.awc"
AWC_RAY = "audio.rpf/sfx/core.radiostation.flash_fm.rpf/rayskiye_tsvety.awc"
AWC_BEAMER = "audio.rpf/sfx/core.radiostation.flash_fm.rpf/beamer_boy.awc"
MAN = "vicerpf-mod.json"

SRC_VERSION = "0.45.0"
DST_VERSION = "0.46.0"
SRC_SOUNDS_SHA = "1ea57fa6897ddda46fcd52edbe21cd0a240b255358957b1ddd7bd56f7813d580"
SRC_MUSIC_SHA = "5840656f3da802d37489c8e95253f005a236435f451874d1b599535026bf0a34"
SRC_BANK_SHA = "b939538debe98ea311272c27ded0be99cd35aef89f175571d29094b192d010a4"
SRC_BUDU_AWC_SHA = "9eec87db86da98fce642180161b62457b23710eec88ca44d12e46f7c2f134152"
SRC_RAY_AWC_SHA = "3da2be11f2fab1b82d7212089e56ca818972ff32e7252b8191311c1a060d37f6"
BEAMER_ASSET = MOD / "assets/audio/beamer_boy.awc"
BEAMER_AWC_SHA = "e4dc94a78af04b97e13988cc9c0c4df24940bb061844e0fa8a9ddc568393c519"
BEAMER_AWC_SIZE = 6195696

# ---- music_common (schema 86) ------------------------------------------------
OUR_STATION = 0xEC536D31
OUR_TL = 0x0F1BFFD1
OUR_TL_ROW = 98221
BUDU_TITLE = 0x7D90A808
RAY_TITLE = 0x3AB8B6E1
BUDU_TAG = 0x2EEBD017
RAY_TAG = 0xE53E38CB       # joaat("konchelga_fm_tag_rayskiye_tsvety")
BEAMER_TAG = 0x95E3B5A7    # joaat("konchelga_fm_tag_beamer_boy")
BEAMER_TITLE = 0xB417AB3E  # joaat("BEAMER BOY")
BUDU_TRACK = 0x29C9079D
RAY_TRACK = 0x8F405242
BEAMER_TRACK = 0x2852675A  # joaat("konchelga_fm_track_beamer_boy")
BUDU_SOUND = 0x852BF263
RAY_SOUND = 0xD1449318
BEAMER_SOUND = 0x575808A4  # joaat("konchelga_fm_sound_beamer_boy")
BUDU_RTT = 0xA0DB2C35
RAY_RTT = 0x0A554F83
BEAMER_RTT = 0xC5EC0C89    # joaat("RTT_575808A4")
BUDU_RTB = 0x6AF066F7
RAY_RTB = 0x034858A1
BEAMER_RTB = 0x6CA04A1D    # joaat("RTB_575808A4")
BUDU_TRACKID = 1003
RAY_TRACKID = 1005
BEAMER_TRACKID = 1006
TAG_TEXT = b"POSHLAYA MOLLY"

SRC_MUSIC_DATA_LEN = 0x6D13C8
SRC_MUSIC_OBJECTS = 86728
SRC_MUSIC_EXT_COUNT = 98225
SRC_MUSIC_EXT_REL_COUNT = 599103
SRC_TL_COUNT = 2
SRC_TL_ROW1 = 98219
SRC_TL_ROW2 = 98220
SRC_FLAGS_BYTE = 2
NEW_FLAGS_BYTE = 3
RAY_TAG_EXT_ROW = 98213       # only title_ray +0x64 uses it (row 98212 stays budu)
EXT_BEAMER_SOUND_ROW = 98225  # kind 2
EXT_BEAMER_TITLE_ROW = 98226  # kind 4
EXT_BEAMER_TAG_ROW = 98227    # kind 4
EXT_BEAMER_TRACK_ROW = 98228  # kind 4
TAG_SIZE = 76
TITLE_SIZE = 108
TRACK_SIZE = 20
META19_SIZE = 20
RTB_SIZE = 68
MUSIC_DATA_DELTA = TAG_SIZE + TAG_SIZE + TITLE_SIZE + TRACK_SIZE + META19_SIZE + RTB_SIZE  # 368
MUSIC_FILE_DELTA = MUSIC_DATA_DELTA + 6 * 8 + 4 * 8 + 4 * 4  # data + index + ext + ext_rel = 464

# ---- sounds_common (schema 166) ----------------------------------------------
BEAMER_LEAF = 0x42B453EF  # joaat("konchelga_fm_sound_beamer_boy__wave")
BEAMER_WAVE = 0x1C520DDD  # joaat("beamer_boy") == AWC cid
BEAMER_CONTAINER = 0xB1FA7D86  # joaat("core.radiostation.flash_fm/beamer_boy")
BEAMER_DURATION_MS = 180094
BEAMER_AWC_CID = 0x1C520DDD
BEAMER_AWC_NS = 17289022
SHARED_DEF_ROWS = (177187, 177188)
SRC_SOUNDS_DATA_LEN = 0x922ECB
BEAMER_SOUND_OFF = 0x922ECB
BEAMER_LEAF_OFF = 0x922EE4
NEW_SOUNDS_DATA_LEN = 0x922EF9
SRC_SREF_COUNT = 198195
BEAMER_LEAF_ROW = 198195
SRC_EXT_REL_COUNT = 363168
BEAMER_EXT_REL_OFFSETS = [0x922EE8, 0x922EF9, 0x922EFD]
SEC1_COUNT_BEFORE = 51815
SEC1_LAST_BEFORE = 0x922EC0
BEAMER_CONT_RELOC = 0x922EEE
SRC_DISTINCT_BANK_IDS = 4992
BEAMER_BANK_ID = 4992
T1_COUNT_OLD = 4992
T1_LEN_OLD = 250848
T1_PAYLOAD_OLD = 250844
T1_STRINGS_OLD = 230876
T1_NEW_NAME = b"Core.RadioStation.flash_fm\\beamer_boy"
T1_NEW_NAME_PADDED = 40

# ---- BankSizes (schema 26) ---------------------------------------------------
BANK_OBJ = 0xDB84788C
BANK_ROW_COUNT_BEFORE = 5957
BANK_ROW_BUDU = (0x4309E344, 6754800, 6754800, 2048, 0x2DF83B87, 2)
BANK_ROW_RAY = (0x5AD782C9, 4768224, 4768224, 2048, 0x2DF83B87, 2)
BANK_ROW_BEAMER = (BEAMER_CONTAINER, BEAMER_AWC_SIZE, BEAMER_AWC_SIZE, 2048, 0x2DF83B87, 2)

# ---- labels (13 locales) -----------------------------------------------------
LOCALES = b45.LOCALES
BEAMER_TITLE_GLOBAL = "0xB417AB3E"  # joaat("BEAMER BOY") == class-12 title object hash
BEAMER_TITLE_TEXT = "Beamer Boy"
BEAMER_ARTIST_GLOBAL = "0x2EEBD017"  # POSHLAYA MOLLY
SRC_TRACKID_KEYS = 1707
NEW_TRACKID_KEYS = 1709
OLD_TRACKID_LABELS = ("0x6AFEAE2D", "0xF0FBBA4D", "0x6EA6EDA0", "0xAEAAED9F")
STOCK_TRACKID_CHECK_KEY = "0xDE689594"  # joaat("7013S") = 'Good 4 U'


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def trackid_rel(loc: str, entry: str) -> str:
    return f"data.rpf/data/lang/{loc}_final.rpf/{entry}"


def beamer_label_keys() -> dict[str, str]:
    k_s = f"0x{na.joaat(f'{BEAMER_TRACKID}S'):08X}"
    k_a = f"0x{na.joaat(f'{BEAMER_TRACKID}A'):08X}"
    assert (k_s, k_a) == ("0x3A9C04A7", "0x479B9EAA")
    assert BEAMER_TITLE_GLOBAL == f"0x{na.joaat('BEAMER BOY'):08X}"
    return {k_s: "title", k_a: "artist"}


def _remove_tree_safely(path: Path, allowed_parent: Path, prefix: str) -> None:
    """Remove a temp tree under work/ without letting the trash shim resurrect big files."""
    path = path.resolve()
    if path.parent != allowed_parent.resolve() or not path.name.startswith(prefix):
        raise ValueError(f"refusing to remove unexpected temp path: {path}")
    if not path.exists():
        return

    def _onerr(func, p, _exc):
        try:
            os.chmod(p, 0o200)
        except OSError:
            pass
        func(p)

    target = Path(tempfile.gettempdir()) / (path.name + "_rm")
    if target.exists():
        shutil.rmtree(target, onerror=_onerr)
    os.rename(path, target)
    shutil.rmtree(target, onerror=_onerr)


def build_tag_bytes() -> bytes:
    b = bytearray(TAG_SIZE)
    b[0] = 7
    b[1:5] = b"\xaa\xaa\xaa\xaa"
    b[5:5 + len(TAG_TEXT)] = TAG_TEXT
    return bytes(b)


def build_title_bytes(title_hash: int, title_text: bytes, tag_ext_row: int) -> bytes:
    if len(title_text) > 63:
        raise na.NativeError("title text too long")
    b = bytearray(TITLE_SIZE)
    b[0] = 12
    b[1:8] = b"\xaa\xaa\xaa\xaa\x00\x00\x00"
    b[8:12] = na.p32(title_hash)
    b[12:12 + len(title_text)] = title_text
    # +0x4c..+0x4f zero, +0x50..+0x5f FF sentinel (same as stock/v0.45 title objects)
    b[0x4C:0x50] = b"\x00" * 4
    b[0x50:0x60] = b"\xff" * 16
    b[0x60:0x64] = na.p32(1)          # tag count
    b[0x64:0x68] = na.p32(tag_ext_row)
    b[0x68:0x6C] = na.p32(0)
    return bytes(b)


def build_track_bytes(track_hash: int, sound_ext_row: int, title_ext_row: int) -> bytes:
    b = bytearray(TRACK_SIZE)
    b[0] = 15
    b[1:8] = b"\xaa\xaa\xaa\xaa\x00\x00\x00"
    b[8:12] = na.p32(track_hash)
    b[12:16] = na.p32(sound_ext_row)
    b[16:20] = na.p32(title_ext_row)
    return bytes(b)


def build_rtt_bytes(trackid: int) -> bytes:
    b = bytearray(META19_SIZE)
    b[0] = 19
    b[1:8] = b"\xaa\xaa\xaa\xaa\x00\x00\x00"
    struct.pack_into("<III", b, 8, 1, 1, trackid)
    return bytes(b)


def build_rtb_bytes(entries: list[tuple[int, int]]) -> bytes:
    b = bytearray(12 + 8 * len(entries))
    b[0] = 19
    b[1:8] = b"\xaa\xaa\xaa\xaa\x00\x00\x00"
    struct.pack_into("<I", b, 8, len(entries))
    for i, (ms, flag) in enumerate(entries):
        struct.pack_into("<II", b, 12 + 8 * i, ms & 0xFFFFFFFF, flag & 0xFFFFFFFF)
    return bytes(b)


def beamer_cue_grid() -> list[tuple[int, int]]:
    dur_ms = (BEAMER_AWC_NS // 2) * 1000.0 / 48000.0
    return list(ma.cue_grid(dur_ms))


def patch_music_common(raw: bytes) -> tuple[bytes, dict]:
    m = na.Meta(raw, "v0.45.0-music")
    if m.schema != na.SCHEMA_MUSIC:
        raise na.NativeError(f"expected schema 86 music_common, got {m.schema}")
    if len(m.data) != SRC_MUSIC_DATA_LEN or len(m.objects) != SRC_MUSIC_OBJECTS:
        raise na.NativeError(f"unexpected music shape: data_len={len(m.data):#x} objects={len(m.objects)}")
    if len(m.ext) != SRC_MUSIC_EXT_COUNT or len(m.ext_rel) != SRC_MUSIC_EXT_REL_COUNT:
        raise na.NativeError(f"unexpected music ext/ext_rel: {len(m.ext)}/{len(m.ext_rel)}")

    # --- verify source state -------------------------------------------------
    st = m.objects[m.by_hash[OUR_STATION]]
    tl = m.objects[m.by_hash[OUR_TL]]
    if (st.cls, st.size) != (16, 408) or (tl.cls, tl.size) != (17, 200):
        raise na.NativeError("station/TL shape changed")
    bst = m.obj_bytes(st)
    btl = m.obj_bytes(tl)
    if struct.unpack_from("<I", bst, 0x38)[0] != 6:
        raise na.NativeError("station +0x38 (tag depth) is not 6")
    if struct.unpack_from("<I", bst, 0x3C)[0] != 19 or struct.unpack_from("<I", bst, 0x124)[0] != 10:
        raise na.NativeError("station slot/pair counts changed")
    if any(struct.unpack_from("<II", bst, 0x128 + 8 * i) != (178, 10485) for i in range(10)):
        raise na.NativeError("station category pairs are not all (178, 10485)")
    if (struct.unpack_from("<I", bst, 0x178)[0] != 1
            or struct.unpack_from("<III", bst, 0x17C) != (178, 64, SRC_FLAGS_BYTE)):
        raise na.NativeError("station 3rd inline table C[0] is not {1: {178, 64, 2}}")
    if struct.unpack_from("<I", bst, 0x188)[0] != 0:
        raise na.NativeError("station +0x188 is not zero")
    if struct.unpack_from("<I", bst, 0x18)[0] != 98224:
        raise na.NativeError("station +0x18 is not our class-30 row 98224")
    if btl[1] != 0x04 or struct.unpack_from("<I", btl, 0x44)[0] != 0xFFFFFFFF:
        raise na.NativeError("TL is not the eligible direct form")
    if (struct.unpack_from("<II", btl, 0x48) != (SRC_TL_COUNT, SRC_TL_ROW1)
            or struct.unpack_from("<I", btl, 0x50)[0] != SRC_TL_ROW2):
        raise na.NativeError("TL rows are not [98219, 98220] with count 2")

    ext_expected = {
        98212: (BUDU_TAG, 4), 98213: (BUDU_TAG, 4),
        98214: (BUDU_SOUND, 2), 98215: (BUDU_TITLE, 4),
        98216: (RAY_SOUND, 2), 98217: (RAY_TITLE, 4),
        98218: (0x2BE42A81, 4), 98219: (BUDU_TRACK, 4), 98220: (RAY_TRACK, 4),
        98221: (OUR_TL, 4), 98222: (OUR_STATION, 4),
        98223: (0x08316417, 4), 98224: (0xEB1CEDD0, 4),
    }
    for row, want in ext_expected.items():
        if m.ext[row] != want:
            raise na.NativeError(f"ext[{row}] is {m.ext[row]}, expected {want}")

    # templates from existing objects
    b_tag = m.obj_bytes(m.objects[m.by_hash[BUDU_TAG]])
    if b_tag != build_tag_bytes():
        raise na.NativeError("budu tag 0x2EEBD017 bytes differ from expected class-7 template")
    b_title_b = m.obj_bytes(m.objects[m.by_hash[BUDU_TITLE]])
    b_title_r = m.obj_bytes(m.objects[m.by_hash[RAY_TITLE]])
    if (b_title_b[0x60:0x68] != struct.pack("<II", 1, 98212)
            or b_title_r[0x60:0x68] != struct.pack("<II", 1, 98213)):
        raise na.NativeError("title tag fields are not (1, 98212)/(1, 98213)")
    if b_title_b[12:0x4C].split(b"\0", 1)[0] != b"BUDU TVOIM PESIKOM":
        raise na.NativeError("budu title text unexpected")
    if b_title_r[12:0x4C].split(b"\0", 1)[0] != b"RAYSKIYE TSVETY":
        raise na.NativeError("rayskiye title text unexpected")
    if m.obj_bytes(m.objects[m.by_hash[BUDU_TRACK]]) != build_track_bytes(BUDU_TRACK, 98214, 98215):
        raise na.NativeError("budu track bytes differ from template")
    if m.obj_bytes(m.objects[m.by_hash[RAY_TRACK]]) != build_track_bytes(RAY_TRACK, 98216, 98217):
        raise na.NativeError("rayskiye track bytes differ from template")
    if m.obj_bytes(m.objects[m.by_hash[BUDU_RTT]]) != build_rtt_bytes(BUDU_TRACKID):
        raise na.NativeError("budu RTT bytes differ from template")
    if m.obj_bytes(m.objects[m.by_hash[RAY_RTT]]) != build_rtt_bytes(RAY_TRACKID):
        raise na.NativeError("rayskiye RTT bytes differ from template")
    cue = beamer_cue_grid()
    rtb_b = m.obj_bytes(m.objects[m.by_hash[BUDU_RTB]])
    if (rtb_b[:8] != b"\x13\xaa\xaa\xaa\xaa\x00\x00\x00" or len(rtb_b) != RTB_SIZE
            or struct.unpack_from("<I", rtb_b, 8)[0] != 7):
        raise na.NativeError("budu RTB shape differs from class-19 RTB template")

    # --- new object hashes / uniqueness --------------------------------------
    if na.joaat("konchelga_fm_tag_rayskiye_tsvety") != RAY_TAG:
        raise na.NativeError("RAY_TAG constant mismatch")
    if na.joaat("konchelga_fm_tag_beamer_boy") != BEAMER_TAG:
        raise na.NativeError("BEAMER_TAG constant mismatch")
    if na.joaat("BEAMER BOY") != BEAMER_TITLE:
        raise na.NativeError("BEAMER_TITLE constant mismatch")
    if na.joaat("konchelga_fm_track_beamer_boy") != BEAMER_TRACK:
        raise na.NativeError("BEAMER_TRACK constant mismatch")
    if na.joaat("konchelga_fm_sound_beamer_boy") != BEAMER_SOUND:
        raise na.NativeError("BEAMER_SOUND constant mismatch")
    if na.joaat("RTT_%08X" % BEAMER_SOUND) != BEAMER_RTT:
        raise na.NativeError("BEAMER_RTT constant mismatch")
    if na.joaat("RTB_%08X" % BEAMER_SOUND) != BEAMER_RTB:
        raise na.NativeError("BEAMER_RTB constant mismatch")
    new_hashes = [RAY_TAG, BEAMER_TAG, BEAMER_TITLE, BEAMER_TRACK, BEAMER_RTT, BEAMER_RTB]
    if len(set(new_hashes)) != len(new_hashes):
        raise na.NativeError("new hashes are not unique")
    ext_hashes = {h for h, _ in m.ext}
    for h in new_hashes:
        if h in m.by_hash:
            raise na.NativeError(f"new hash 0x{h:08x} collides with an existing music object")
        if h in ext_hashes:
            raise na.NativeError(f"new hash 0x{h:08x} collides with an existing ext row hash")

    # --- build new objects ----------------------------------------------------
    new_objs = [
        ("tag_rayskiye", RAY_TAG, build_tag_bytes()),
        ("tag_beamer", BEAMER_TAG, build_tag_bytes()),
        ("title_beamer", BEAMER_TITLE, build_title_bytes(BEAMER_TITLE, b"BEAMER BOY", EXT_BEAMER_TAG_ROW)),
        ("track_beamer", BEAMER_TRACK, build_track_bytes(BEAMER_TRACK, EXT_BEAMER_SOUND_ROW, EXT_BEAMER_TITLE_ROW)),
        ("rtt_beamer", BEAMER_RTT, build_rtt_bytes(BEAMER_TRACKID)),
        ("rtb_beamer", BEAMER_RTB, build_rtb_bytes(cue)),
    ]
    data = bytearray(m.data)
    new_index_add: list[tuple[int, int]] = []
    obj_offs: dict[str, int] = {}
    for name, h, b in new_objs:
        if len(b) % 4:
            raise na.NativeError(f"new object {name} is not 4-byte aligned in size")
        off = len(data)
        if off % 4:
            raise na.NativeError(f"new object {name} offset {off:#x} is not 4-aligned")
        data.extend(b)
        obj_offs[name] = off
        new_index_add.append((h, off))
    if len(data) - len(m.data) != MUSIC_DATA_DELTA or len(data) != SRC_MUSIC_DATA_LEN + MUSIC_DATA_DELTA:
        raise na.NativeError("music data delta mismatch")

    # --- in-place patches: station flags + TL count/row3 ---------------------
    struct.pack_into("<I", data, st.off + 0x184, NEW_FLAGS_BYTE)
    struct.pack_into("<I", data, tl.off + 0x48, SRC_TL_COUNT + 1)
    struct.pack_into("<I", data, tl.off + 0x54, EXT_BEAMER_TRACK_ROW)

    # --- ext / ext_rel --------------------------------------------------------
    new_ext = list(m.ext)
    new_ext[RAY_TAG_EXT_ROW] = (RAY_TAG, 4)
    new_ext += [
        (BEAMER_SOUND, 2),
        (BEAMER_TITLE, 4),
        (BEAMER_TAG, 4),
        (BEAMER_TRACK, 4),
    ]
    if (len(new_ext) != SRC_MUSIC_EXT_COUNT + 4
            or new_ext[EXT_BEAMER_SOUND_ROW] != (BEAMER_SOUND, 2)
            or new_ext[EXT_BEAMER_TITLE_ROW] != (BEAMER_TITLE, 4)
            or new_ext[EXT_BEAMER_TAG_ROW] != (BEAMER_TAG, 4)
            or new_ext[EXT_BEAMER_TRACK_ROW] != (BEAMER_TRACK, 4)):
        raise na.NativeError("ext row layout mismatch")
    added_rel = [
        8 + tl.off + 0x54,
        8 + obj_offs["title_beamer"] + 0x64,
        8 + obj_offs["track_beamer"] + 0x0C,
        8 + obj_offs["track_beamer"] + 0x10,
    ]
    if len(set(added_rel)) != 4:
        raise na.NativeError("new relocation offsets are not unique")
    old_rel = set(m.ext_rel)
    for r in added_rel:
        if r in old_rel:
            raise na.NativeError(f"new relocation {r:#x} already present")
    new_rel = sorted(m.ext_rel + added_rel)
    if len(new_rel) != SRC_MUSIC_EXT_REL_COUNT + 4:
        raise na.NativeError("ext_rel count mismatch")

    sort_key = m.index_sort_key()
    new_index = sorted(m.index + new_index_add, key=lambda t: sort_key(t[0]))
    if len(new_index) != SRC_MUSIC_OBJECTS + 6:
        raise na.NativeError("music index count mismatch")

    tail = (
        b"".join(m.tables)
        + na.p32(len(new_index))
        + b"".join(struct.pack("<II", h, off) for h, off in new_index)
        + b"".join(m.sections)
        + na.p32(len(new_ext))
        + b"".join(struct.pack("<II", h, k) for h, k in new_ext)
        + na.p32(len(new_rel))
        + b"".join(na.p32(r) for r in new_rel)
    )
    out = struct.pack("<II", na.SCHEMA_MUSIC, len(data)) + bytes(data) + tail
    if len(out) - len(raw) != MUSIC_FILE_DELTA:
        raise na.NativeError(f"music file delta {len(out) - len(raw)} != {MUSIC_FILE_DELTA}")

    # --- fail-closed read-back ------------------------------------------------
    after = na.Meta(out, "v0.46.0-music")
    if (after.schema, len(after.data), len(after.objects)) != (86, SRC_MUSIC_DATA_LEN + MUSIC_DATA_DELTA,
                                                               SRC_MUSIC_OBJECTS + 6):
        raise na.NativeError("music header/object count read-back failed")
    if after.tables != m.tables or after.sections != m.sections:
        raise na.NativeError("music tables/sections changed")
    if after.ext[:RAY_TAG_EXT_ROW] != m.ext[:RAY_TAG_EXT_ROW]:
        raise na.NativeError("ext rows before 98213 changed")
    if after.ext[RAY_TAG_EXT_ROW] != (RAY_TAG, 4):
        raise na.NativeError("ext[98213] is not the new rayskiye tag")
    if after.ext[RAY_TAG_EXT_ROW + 1:SRC_MUSIC_EXT_COUNT] != m.ext[RAY_TAG_EXT_ROW + 1:SRC_MUSIC_EXT_COUNT]:
        raise na.NativeError("ext rows 98214..98224 changed")
    if after.ext[SRC_MUSIC_EXT_COUNT:] != [(BEAMER_SOUND, 2), (BEAMER_TITLE, 4),
                                           (BEAMER_TAG, 4), (BEAMER_TRACK, 4)]:
        raise na.NativeError("ext appended rows mismatch")
    if after.ext_rel != new_rel or after.ext_rel != sorted(after.ext_rel):
        raise na.NativeError("ext_rel read-back mismatch")
    # old objects: only station (+0x184) and TL (+0x48, +0x54) may change
    after_by_hash = {o.hash: o for o in after.objects}
    if len(after.objects) != len(m.objects) + 6:
        raise na.NativeError("music object count delta != 6")
    changed_old = []
    for o0 in m.objects:
        o1 = after_by_hash[o0.hash]
        if (o1.off, o1.size, o1.cls) != (o0.off, o0.size, o0.cls):
            raise na.NativeError(f"existing object header moved: 0x{o0.hash:08x}")
        b0, b1 = m.obj_bytes(o0), after.obj_bytes(o1)
        if b0 != b1:
            changed_old.append(o0.hash)
            if o0.hash == OUR_STATION:
                if b1[:0x184] != b0[:0x184] or b1[0x188:] != b0[0x188:]:
                    raise na.NativeError("station bytes outside +0x184 changed")
                if struct.unpack_from("<I", b1, 0x184)[0] != NEW_FLAGS_BYTE:
                    raise na.NativeError("station flags read-back != 3")
            elif o0.hash == OUR_TL:
                if b1[:0x48] != b0[:0x48] or b1[0x4C:0x54] != b0[0x4C:0x54] or b1[0x58:] != b0[0x58:]:
                    raise na.NativeError("TL bytes outside +0x48/+0x54 changed")
                if struct.unpack_from("<III", b1, 0x48) != (3, SRC_TL_ROW1, SRC_TL_ROW2):
                    raise na.NativeError("TL rows read-back != [98219,98220,98228]")
                if struct.unpack_from("<I", b1, 0x54)[0] != EXT_BEAMER_TRACK_ROW:
                    raise na.NativeError("TL row3 read-back != 98228")
            else:
                raise na.NativeError(f"unexpected old object changed: 0x{o0.hash:08x}")
    if sorted(changed_old) != sorted([OUR_STATION, OUR_TL]):
        raise na.NativeError(f"unexpected changed old object set: {changed_old}")
    # new objects exact bytes
    for name, h, b in new_objs:
        o1 = after.objects[after.by_hash[h]]
        if after.obj_bytes(o1) != b or o1.off != obj_offs[name]:
            raise na.NativeError(f"new object {name} read-back mismatch")
    # relocations present for new fields
    relset = set(after.ext_rel)
    for r in added_rel:
        if r not in relset:
            raise na.NativeError(f"new relocation missing: {r:#x}")
    # semantic graph read-back
    bt1 = after.obj_bytes(after.objects[after.by_hash[OUR_TL]])
    rows = [struct.unpack_from("<I", bt1, 0x4C + 4 * i)[0] for i in range(3)]
    if rows != [98219, 98220, 98228]:
        raise na.NativeError(f"TL rows after = {rows}")
    tracks = []
    for r in rows:
        h, kind = after.ext[r]
        if kind != 4:
            raise na.NativeError(f"TL row {r} ext kind {kind} != 4")
        to = after.objects[after.by_hash[h]]
        if to.cls != 15:
            raise na.NativeError(f"TL row {r} target 0x{h:08x} is class {to.cls}, not 15")
        tracks.append(h)
    if tracks != [BUDU_TRACK, RAY_TRACK, BEAMER_TRACK]:
        raise na.NativeError(f"TL track order unexpected: {[hex(x) for x in tracks]}")
    # tag pointers: budu -> 0x2EEBD017, ray -> RAY_TAG, beamer -> BEAMER_TAG
    for th, want_tag in ((BUDU_TITLE, BUDU_TAG), (RAY_TITLE, RAY_TAG), (BEAMER_TITLE, BEAMER_TAG)):
        tb = after.obj_bytes(after.objects[after.by_hash[th]])
        row = struct.unpack_from("<I", tb, 0x64)[0]
        if struct.unpack_from("<I", tb, 0x60)[0] != 1 or row >= len(after.ext):
            raise na.NativeError(f"title 0x{th:08x} tag count/row invalid")
        thash, tkind = after.ext[row]
        if thash != want_tag or tkind != 4:
            raise na.NativeError(f"title 0x{th:08x} tag -> 0x{thash:08x}, expected 0x{want_tag:08x}")
        tag_obj = after.objects[after.by_hash[thash]]
        if tag_obj.cls != 7 or after.obj_bytes(tag_obj) != build_tag_bytes():
            raise na.NativeError(f"tag object 0x{thash:08x} shape/bytes invalid")
        if (8 + after.objects[after.by_hash[th]].off + 0x64) not in relset:
            raise na.NativeError(f"title 0x{th:08x} +0x64 not relocated")
    # beamer chain: track -> sound(2) + title(4); RTT/RTB contents
    tbb = after.obj_bytes(after.objects[after.by_hash[BEAMER_TRACK]])
    srow, trow = struct.unpack_from("<II", tbb, 0x0C)
    if (after.ext[srow], after.ext[trow]) != ((BEAMER_SOUND, 2), (BEAMER_TITLE, 4)):
        raise na.NativeError("beamer track ext refs wrong")
    rtt = after.obj_bytes(after.objects[after.by_hash[BEAMER_RTT]])
    if struct.unpack_from("<III", rtt, 8) != (1, 1, BEAMER_TRACKID):
        raise na.NativeError("beamer RTT contents wrong")
    rtb = after.obj_bytes(after.objects[after.by_hash[BEAMER_RTB]])
    if len(rtb) != RTB_SIZE or struct.unpack_from("<I", rtb, 8)[0] != 7:
        raise na.NativeError("beamer RTB shape wrong")
    rtb_entries = [struct.unpack_from("<II", rtb, 12 + 8 * i) for i in range(7)]
    if rtb_entries != cue:
        raise na.NativeError(f"beamer RTB entries {rtb_entries} != cue grid {cue}")

    diff_bytes = [i for i in range(SRC_MUSIC_DATA_LEN) if raw[8 + i] != out[8 + i]]
    info = dict(
        sha256_before=sha(raw), sha256_after=sha(out),
        size_before=len(raw), size_after=len(out), size_delta=len(out) - len(raw),
        data_len_before=SRC_MUSIC_DATA_LEN, data_len_after=len(after.data),
        data_delta=MUSIC_DATA_DELTA, objects_before=SRC_MUSIC_OBJECTS, objects_after=len(after.objects),
        ext_before=SRC_MUSIC_EXT_COUNT, ext_after=len(after.ext),
        ext_rel_before=SRC_MUSIC_EXT_REL_COUNT, ext_rel_after=len(after.ext_rel),
        old_data_bytes_changed=len(diff_bytes), old_data_changed_offsets=diff_bytes,
        tl_count_before=SRC_TL_COUNT, tl_count_after=3,
        tl_rows_before=[SRC_TL_ROW1, SRC_TL_ROW2], tl_rows_after=[98219, 98220, EXT_BEAMER_TRACK_ROW],
        tl_track_hashes=[f"0x{x:08x}" for x in tracks],
        flags_byte_before=SRC_FLAGS_BYTE, flags_byte_after=NEW_FLAGS_BYTE,
        tags=dict(budu=f"0x{BUDU_TAG:08x}", rayskiye=f"0x{RAY_TAG:08x}", beamer=f"0x{BEAMER_TAG:08x}",
                  tag_text=TAG_TEXT.decode("ascii"),
                  rayskiye_ext_row_before=f"0x{BUDU_TAG:08x}", rayskiye_ext_row_after=f"0x{RAY_TAG:08x}",
                  beamer_ext_row=EXT_BEAMER_TAG_ROW),
        new_objects=[dict(name=n, hash=f"0x{h:08x}", data_off=obj_offs[n], size=len(b))
                     for n, h, b in new_objs],
        new_ext_rows=dict(sound=EXT_BEAMER_SOUND_ROW, title=EXT_BEAMER_TITLE_ROW,
                          tag=EXT_BEAMER_TAG_ROW, track=EXT_BEAMER_TRACK_ROW),
        new_ext_rel_offsets=[f"0x{x:x}" for x in added_rel],
        beamer_rtt=dict(hash=f"0x{BEAMER_RTT:08x}", trackid=BEAMER_TRACKID, ms_pos=1),
        beamer_rtb=dict(hash=f"0x{BEAMER_RTB:08x}", entries=[[ms, flag] for ms, flag in cue]),
        index_tables_sections_other_objects_unchanged=True,
    )
    return out, info


def patch_sounds(raw: bytes) -> tuple[bytes, dict]:
    m = na.Meta(raw, "v0.45.0-sounds")
    if m.schema != na.SCHEMA_SOUNDS:
        raise na.NativeError(f"expected schema 166 sounds_common, got {m.schema}")
    if len(m.data) != SRC_SOUNDS_DATA_LEN:
        raise na.NativeError(f"unexpected sounds data_len {len(m.data):#x}")

    _, srows = na.sound_ref_table(m)
    if len(srows) != SRC_SREF_COUNT:
        raise na.NativeError(f"unexpected sref count {len(srows)}")
    _, n_rel, rel = b44.ext_rel_span(m)
    if n_rel != SRC_EXT_REL_COUNT:
        raise na.NativeError(f"unexpected ext_rel count {n_rel}")
    if srows[SHARED_DEF_ROWS[0]] != (0xB301223E, 2) or srows[SHARED_DEF_ROWS[1]] != (0x20E07DFF, 2):
        raise na.NativeError("shared radio definition sref rows changed")
    if srows[198193] != (0x3A80D69F, 2) or srows[198194] != (0x70AF47E1, 2):
        raise na.NativeError("budu/rayskiye class-8 sref rows changed")

    # templates from existing budu/rayskiye objects
    c8_b = m.obj_bytes(m.objects[m.by_hash[BUDU_SOUND]])
    c8_r = m.obj_bytes(m.objects[m.by_hash[RAY_SOUND]])
    if len(c8_b) != 25 or len(c8_r) != 25:
        raise na.NativeError("existing class-8 objects are not 25 B")
    for b8, dur, row in ((c8_b, 196341, 198193), (c8_r, 138513, 198194)):
        if b8[:15] != na.SOUND_CLASS8_HEADER or b8[19:21] != b"\x0c\x01":
            raise na.NativeError("existing class-8 header/marker differs from template")
        if struct.unpack_from("<I", b8, 15)[0] != dur or struct.unpack_from("<I", b8, 21)[0] != row:
            raise na.NativeError("existing class-8 duration/row differs from template")
    lf_b = m.obj_bytes(m.objects[m.by_hash[0x3A80D69F]])
    lf_r = m.obj_bytes(m.objects[m.by_hash[0x70AF47E1]])
    if (struct.unpack_from("<I", lf_b, 2)[0], struct.unpack_from("<I", lf_b, 6)[0]) != (0x4309E344, 0xD7082B91):
        raise na.NativeError("budu leaf keys unexpected")
    if (struct.unpack_from("<I", lf_r, 2)[0], struct.unpack_from("<I", lf_r, 6)[0]) != (0x5AD782C9, 0x08DE8DA2):
        raise na.NativeError("rayskiye leaf keys unexpected")
    for lf in (lf_b, lf_r):
        if (lf[:2], lf[10:13], struct.unpack_from("<II", lf, 13)) != (b"\x0c\x00", b"\x00\x00\x02", SHARED_DEF_ROWS):
            raise na.NativeError("existing leaf shape/def rows differ from template")

    if na.joaat("konchelga_fm_sound_beamer_boy") != BEAMER_SOUND:
        raise na.NativeError("BEAMER_SOUND constant mismatch")
    if na.joaat("konchelga_fm_sound_beamer_boy__wave") != BEAMER_LEAF:
        raise na.NativeError("BEAMER_LEAF constant mismatch")
    if na.joaat("beamer_boy") != BEAMER_WAVE or BEAMER_WAVE != BEAMER_AWC_CID:
        raise na.NativeError("BEAMER_WAVE/AWC cid mismatch")
    if na.joaat("core.radiostation.flash_fm/beamer_boy") != BEAMER_CONTAINER:
        raise na.NativeError("BEAMER_CONTAINER constant mismatch")
    for h in (BEAMER_SOUND, BEAMER_LEAF):
        if h in m.by_hash:
            raise na.NativeError(f"beamer sounds hash 0x{h:08x} already exists")
        if h in {x[0] for x in srows}:
            raise na.NativeError(f"beamer sounds hash 0x{h:08x} already in sref")
    if struct.pack("<I", BEAMER_CONTAINER) in raw:
        raise na.NativeError("beamer container key already present in sounds_common")

    # new class-8 + leaf bytes
    c8_new = bytearray(na.SOUND_CLASS8_HEADER + na.p32(BEAMER_DURATION_MS) + b"\x0c\x01" + na.p32(BEAMER_LEAF_ROW))
    lf_new = (b"\x0c\x00" + na.p32(BEAMER_CONTAINER) + na.p32(BEAMER_WAVE) + b"\x00\x00\x02"
              + na.p32(SHARED_DEF_ROWS[0]) + na.p32(SHARED_DEF_ROWS[1]))
    if len(c8_new) != 25 or len(lf_new) != 21:
        raise na.NativeError("new sounds object size mismatch")
    # sanity: rebuilding budu/rayskiye with the same builders reproduces their bytes
    if (na.SOUND_CLASS8_HEADER + na.p32(196341) + b"\x0c\x01" + na.p32(198193)) != c8_b:
        raise na.NativeError("class-8 template rebuild != budu bytes")
    if (b"\x0c\x00" + na.p32(0x4309E344) + na.p32(0xD7082B91) + b"\x00\x00\x02"
            + na.p32(177187) + na.p32(177188)) != lf_b:
        raise na.NativeError("leaf template rebuild != budu bytes")

    data = bytearray(m.data)
    if len(data) != BEAMER_SOUND_OFF:
        raise na.NativeError("beamer sound offset mismatch")
    data += c8_new
    if len(data) != BEAMER_LEAF_OFF:
        raise na.NativeError("beamer leaf offset mismatch")
    data += lf_new
    if len(data) != NEW_SOUNDS_DATA_LEN:
        raise na.NativeError("new sounds data_len mismatch")

    # --- tail: section 1, sref, ext_rel ---------------------------------------
    tail = m.tail
    p = 0
    n0 = na.u32(tail, p)
    p += 4 + 4 * n0
    s1_cnt_at = p
    c1 = na.u32(tail, p)
    s1_entries = list(struct.unpack_from(f"<{c1}I", tail, p + 4))
    s1_end = p + 4 + 4 * c1
    if c1 != SEC1_COUNT_BEFORE or s1_entries[-1] != SEC1_LAST_BEFORE:
        raise na.NativeError(f"section 1 state unexpected: count={c1}, last={s1_entries[-1]:#x}")
    if s1_entries != sorted(set(s1_entries)) or BEAMER_CONT_RELOC in s1_entries:
        raise na.NativeError("section 1 not strictly sorted or beamer offset already present")
    n2 = na.u32(tail, s1_end)
    s2_end = s1_end + 4 + 4 * n2
    ref_at, _ = na.sound_ref_table(m)
    if ref_at != s2_end:
        raise na.NativeError(f"section 2 does not end at sref (s2_end={s2_end}, ref={ref_at})")
    if tail[s1_end:ref_at] != tail[s1_end:ref_at]:
        raise na.NativeError("section 2 copy error")
    ns = len(srows)
    after_rows = ref_at + 4 + 8 * ns
    if na.u32(tail, after_rows) != n_rel or after_rows + 4 + 4 * n_rel != len(tail):
        raise na.NativeError("ext_rel tail shape unexpected")
    if rel != sorted(rel) or rel != sorted(set(rel)):
        raise na.NativeError("source ext_rel not strictly sorted")
    for off in BEAMER_EXT_REL_OFFSETS:
        if off in set(rel):
            raise na.NativeError(f"beamer ext_rel offset {off:#x} already present")
    if rel[-1] >= BEAMER_EXT_REL_OFFSETS[0]:
        raise na.NativeError("beamer ext_rel offsets not above existing last offset")

    new_s1 = s1_entries + [BEAMER_CONT_RELOC]
    new_rows = srows + [(BEAMER_LEAF, 2)]
    new_rel = rel + BEAMER_EXT_REL_OFFSETS
    new_tail = (
        tail[:s1_cnt_at]
        + na.p32(c1 + 1)
        + struct.pack(f"<{len(new_s1)}I", *new_s1)
        + tail[s1_end:ref_at]
        + na.p32(ns + 1)
        + b"".join(struct.pack("<II", h, k) for h, k in new_rows)
        + na.p32(len(new_rel))
        + struct.pack(f"<{len(new_rel)}I", *new_rel)
    )

    # --- table 1: append beamer container name --------------------------------
    q = 8 + SRC_SOUNDS_DATA_LEN
    len0, cnt0 = struct.unpack_from("<II", raw, q)
    q2 = q + 4 + len0
    len1, cnt1 = struct.unpack_from("<II", raw, q2)
    index_at = q2 + 4 + len1
    if index_at != m.index_at or (len0, cnt0) != (7772, 592):
        raise na.NativeError("table0/index_at mismatch")
    if (len1, cnt1) != (T1_LEN_OLD, T1_COUNT_OLD):
        raise na.NativeError(f"table1 header mismatch: {len1}/{cnt1}")
    enc = raw[q2 + 8:index_at]
    if len(enc) != T1_PAYLOAD_OLD:
        raise na.NativeError(f"table1 payload len {len(enc)}")
    dec = b43._decode_t1(enc)
    if len(dec) != T1_PAYLOAD_OLD:
        raise na.NativeError("decoded table1 length")
    offs = list(struct.unpack_from(f"<{T1_COUNT_OLD}I", dec, 0))
    strings = dec[T1_COUNT_OLD * 4:]
    if len(strings) != T1_STRINGS_OLD or offs[-1] != 230832 or offs[-2] != 230784:
        raise na.NativeError(f"table1 strings/offsets unexpected: {len(strings)} {offs[-2:]}")
    if any(offs[i] >= offs[i + 1] for i in range(T1_COUNT_OLD - 1)):
        raise na.NativeError("table1 offsets not increasing")
    if strings[offs[4991]:].split(b"\x00", 1)[0] != b"Core.RadioStation.flash_fm\\rayskiye_tsvety":
        raise na.NativeError("table1 name 4991 unexpected")
    name_raw = T1_NEW_NAME + b"\x00"
    pad = (-len(name_raw)) % 4
    name_block = name_raw + b"\x00" * pad
    if len(name_block) != T1_NEW_NAME_PADDED:
        raise na.NativeError(f"new table1 name block {len(name_block)} != {T1_NEW_NAME_PADDED}")
    new_strings = strings + name_block
    new_offs = offs + [len(strings)]
    new_dec = struct.pack(f"<{T1_COUNT_OLD + 1}I", *new_offs) + new_strings
    if len(new_dec) % 4 or len(new_dec) != T1_PAYLOAD_OLD + 4 + T1_NEW_NAME_PADDED:
        raise na.NativeError(f"new decoded table1 size {len(new_dec)} not aligned/expected")
    new_enc = b43._encode_t1(new_dec)
    if len(new_enc) != len(new_dec) or b43._decode_t1(new_enc) != new_dec:
        raise na.NativeError("table1 encode round-trip failed")
    new_len1 = 4 + len(new_enc)
    new_cnt1 = T1_COUNT_OLD + 1

    sort_key = m.index_sort_key()
    new_index = sorted(m.index + [(BEAMER_SOUND, BEAMER_SOUND_OFF), (BEAMER_LEAF, BEAMER_LEAF_OFF)],
                       key=lambda t: sort_key(t[0]))
    out = (
        struct.pack("<II", na.SCHEMA_SOUNDS, len(data)) + bytes(data)
        + m.tables[0]
        + struct.pack("<II", new_len1, new_cnt1) + new_enc
        + na.p32(len(new_index))
        + b"".join(struct.pack("<II", h, off) for h, off in new_index)
        + new_tail
    )
    if len(out) - len(raw) != 130:
        raise na.NativeError(f"sounds file delta {len(out) - len(raw)} != 130")

    # --- fail-closed read-back ------------------------------------------------
    after = na.Meta(out, "v0.46.0-sounds")
    if (after.schema, len(after.data), len(after.objects)) != (166, NEW_SOUNDS_DATA_LEN, len(m.objects) + 2):
        raise na.NativeError("sounds header/object count read-back failed")
    if after.tables[0] != m.tables[0]:
        raise na.NativeError("sounds table0 changed")
    after_by_hash = {o.hash: o for o in after.objects}
    for o0 in m.objects:
        o1 = after_by_hash[o0.hash]
        if (o1.off, o1.size, o1.cls) != (o0.off, o0.size, o0.cls):
            raise na.NativeError(f"existing sounds object moved: 0x{o0.hash:08x}")
        if after.obj_bytes(o1) != m.obj_bytes(o0):
            raise na.NativeError(f"existing sounds object changed: 0x{o0.hash:08x}")
    if after.obj_bytes(after.objects[after.by_hash[BEAMER_SOUND]]) != bytes(c8_new):
        raise na.NativeError("beamer class-8 read-back mismatch")
    if after.obj_bytes(after.objects[after.by_hash[BEAMER_LEAF]]) != lf_new:
        raise na.NativeError("beamer leaf read-back mismatch")
    ref_a, rows_a = na.sound_ref_table(after)
    if rows_a != new_rows or ref_a != ref_at + 4:
        # section 1 grew by 4 bytes before the sref table
        raise na.NativeError(f"sref read-back mismatch (ref_a={ref_a}, ref_at={ref_at})")
    _, n_rel_a, rel_a = b44.ext_rel_span(after)
    if n_rel_a != n_rel + 3 or rel_a != new_rel:
        raise na.NativeError("ext_rel read-back mismatch")
    # section 1 read-back
    pa = 0
    n0a = na.u32(after.tail, pa)
    pa += 4 + 4 * n0a
    c1a = na.u32(after.tail, pa)
    entries_a = list(struct.unpack_from(f"<{c1a}I", after.tail, pa + 4))
    if c1a != c1 + 1 or entries_a != new_s1:
        raise na.NativeError("section 1 read-back mismatch")
    # table1 decode read-back
    l1a, c1n = struct.unpack_from("<II", out, 8 + NEW_SOUNDS_DATA_LEN + 4 + len0)
    if (l1a, c1n) != (new_len1, new_cnt1):
        raise na.NativeError("table1 header read-back mismatch")
    enc_a = out[8 + NEW_SOUNDS_DATA_LEN + 4 + len0 + 8:after.index_at]
    dec_a = b43._decode_t1(enc_a)
    if dec_a != new_dec:
        raise na.NativeError("table1 decode read-back mismatch")
    offs_a = list(struct.unpack_from(f"<{new_cnt1}I", dec_a, 0))
    strings_a = dec_a[new_cnt1 * 4:]
    if offs_a != new_offs or strings_a != new_strings:
        raise na.NativeError("table1 offsets/strings read-back mismatch")
    if strings_a[offs_a[4992]:].split(b"\x00", 1)[0] != T1_NEW_NAME:
        raise na.NativeError("table1 name 4992 read-back mismatch")
    for i in range(T1_COUNT_OLD):
        a0 = offs[i]
        b0 = offs[i + 1] if i + 1 < T1_COUNT_OLD else len(strings)
        a1 = offs_a[i]
        b1 = offs_a[i + 1]
        if strings_a[a1:b1] != strings[a0:b0]:
            raise na.NativeError(f"table1 name {i} changed")
    # bank ids: existing unchanged, new container key -> 4992
    keys_before = na.reloc_keys(raw)
    ids_before = na.intern_ids(keys_before)
    if len(ids_before) != SRC_DISTINCT_BANK_IDS or ids_before.get(0x4309E344) != 4990 or ids_before.get(0x5AD782C9) != 4991:
        raise na.NativeError("source bank id map unexpected")
    keys_after = na.reloc_keys(out)
    ids_after = na.intern_ids(keys_after)
    if (set(ids_after) - set(ids_before) != {BEAMER_CONTAINER} or len(ids_after) != len(ids_before) + 1
            or any(ids_after[k] != v for k, v in ids_before.items())
            or ids_after[BEAMER_CONTAINER] != BEAMER_BANK_ID):
        raise na.NativeError("bank id map read-back mismatch")
    if struct.unpack_from("<I", out, BEAMER_CONT_RELOC)[0] != BEAMER_CONTAINER:
        raise na.NativeError("section 1 beamer offset does not read the container key")

    info = dict(
        sha256_before=sha(raw), sha256_after=sha(out),
        size_before=len(raw), size_after=len(out), size_delta=len(out) - len(raw),
        data_len_before=SRC_SOUNDS_DATA_LEN, data_len_after=NEW_SOUNDS_DATA_LEN,
        beamer_class8_off=BEAMER_SOUND_OFF, beamer_leaf_off=BEAMER_LEAF_OFF,
        beamer_class8_hash=f"0x{BEAMER_SOUND:08x}", beamer_leaf_hash=f"0x{BEAMER_LEAF:08x}",
        beamer_duration_ms=BEAMER_DURATION_MS, beamer_container_key=f"0x{BEAMER_CONTAINER:08x}",
        beamer_wave_key=f"0x{BEAMER_WAVE:08x}",
        sref_count_before=SRC_SREF_COUNT, sref_count_after=len(rows_a), beamer_sref_row=BEAMER_LEAF_ROW,
        ext_rel_count_before=SRC_EXT_REL_COUNT, ext_rel_count_after=n_rel_a,
        beamer_ext_rel_offsets=[f"0x{x:x}" for x in BEAMER_EXT_REL_OFFSETS],
        sec1_count_before=c1, sec1_count_after=c1a,
        sec1_last_before_hex=f"0x{s1_entries[-1]:x}", sec1_added_hex=f"0x{BEAMER_CONT_RELOC:x}",
        sec1_new_last_hex=f"0x{entries_a[-1]:x}",
        distinct_bank_ids_before=len(ids_before), distinct_bank_ids_after=len(ids_after),
        beamer_bank_id=ids_after[BEAMER_CONTAINER],
        existing_bank_ids_unchanged=True,
        table1_count_before=T1_COUNT_OLD, table1_count_after=new_cnt1,
        table1_name4992=T1_NEW_NAME.decode("ascii"),
        table1_len1_before=len1, table1_len1_after=new_len1,
        table1_payload_before=T1_PAYLOAD_OLD, table1_payload_after=len(new_dec),
        table1_strings_before=T1_STRINGS_OLD, table1_strings_after=len(new_strings),
        table1_roundtrip=True,
        other_objects_unchanged=True,
    )
    return out, info


def patch_bank(raw: bytes) -> tuple[bytes, dict]:
    m = na.Meta(raw, "v0.45.0-bank")
    if m.schema != 26:
        raise na.NativeError(f"unexpected BankSizes schema {m.schema}")
    if BANK_OBJ not in m.by_hash:
        raise na.NativeError("BankSizes object 0xDB84788C absent")
    o = m.objects[m.by_hash[BANK_OBJ]]
    if o.cls != 27 or o.size != 12 + BANK_ROW_COUNT_BEFORE * 24:
        raise na.NativeError(f"BankSizes object shape {o.cls}/{o.size}")
    b = m.obj_bytes(o)
    if (struct.unpack_from("<I", b, 0)[0], struct.unpack_from("<I", b, 4)[0],
            struct.unpack_from("<I", b, 8)[0]) != (0x02FB3C1B, 0xAAAAAAAA, BANK_ROW_COUNT_BEFORE):
        raise na.NativeError("BankSizes header unexpected")
    rows = [struct.unpack_from("<6I", b, 12 + 24 * i) for i in range(BANK_ROW_COUNT_BEFORE)]
    if rows[-2] != BANK_ROW_BUDU or rows[-1] != BANK_ROW_RAY:
        raise na.NativeError(f"BankSizes last rows unexpected: {rows[-2:]} ")
    if any(r[0] == BEAMER_CONTAINER for r in rows):
        raise na.NativeError("beamer BankSizes row already present")
    if struct.pack("<I", BEAMER_CONTAINER) in raw:
        raise na.NativeError("beamer key already present in BankSizes raw")

    insert_at = o.off + o.size
    row_bytes = struct.pack("<6I", *BANK_ROW_BEAMER)
    data = bytearray(m.data[:insert_at]) + row_bytes + m.data[insert_at:]
    struct.pack_into("<I", data, o.off + 8, BANK_ROW_COUNT_BEFORE + 1)
    entries = [(h, off + 24 if off >= insert_at else off) for h, off in m.index]
    out = (
        struct.pack("<II", 26, len(data)) + bytes(data)
        + b"".join(m.tables)
        + na.p32(len(entries))
        + b"".join(struct.pack("<II", h, off) for h, off in entries)
        + m.tail
    )
    if len(out) - len(raw) != 24:
        raise na.NativeError(f"BankSizes delta {len(out) - len(raw)} != 24")

    after = na.Meta(out, "v0.46.0-bank")
    if (after.schema, len(after.data), after.tables, after.tail) != (26, len(m.data) + 24, m.tables, m.tail):
        raise na.NativeError("BankSizes header/tables/tail changed")
    if len(after.objects) != len(m.objects):
        raise na.NativeError("BankSizes object count changed")
    o1 = after.objects[after.by_hash[BANK_OBJ]]
    if (o1.cls, o1.size, o1.off) != (27, o.size + 24, o.off):
        raise na.NativeError("BankSizes object header read-back failed")
    b1 = after.obj_bytes(o1)
    if (struct.unpack_from("<I", b1, 8)[0] != BANK_ROW_COUNT_BEFORE + 1
            or b1[:8] != b[:8] or b1[12:12 + o.size - 12] != b[12:]
            or struct.unpack_from("<6I", b1, 12 + 24 * BANK_ROW_COUNT_BEFORE) != BANK_ROW_BEAMER):
        raise na.NativeError("BankSizes rows read-back failed")
    after_by_hash = {x.hash: x for x in after.objects}
    for x0 in m.objects:
        x1 = after_by_hash[x0.hash]
        exp_off = x0.off + 24 if x0.off >= insert_at else x0.off
        if x1.off != exp_off or x1.cls != x0.cls:
            raise na.NativeError(f"BankSizes object moved wrongly: 0x{x0.hash:08x}")
        if x0.hash == BANK_OBJ:
            if x1.size != x0.size + 24:
                raise na.NativeError("BankSizes object size read-back failed")
            continue
        if x1.size != x0.size or after.obj_bytes(x1) != m.obj_bytes(x0):
            raise na.NativeError(f"BankSizes object bytes changed: 0x{x0.hash:08x}")
    if after.index != entries:
        raise na.NativeError("BankSizes index order/offset mismatch")
    after.index_sort_key()
    # locate rows by key in the rebuilt file
    def find_rows(buf: bytes, key: int) -> list[tuple[int, tuple[int, ...]]]:
        res = []
        pos = 0
        needle = struct.pack("<I", key)
        while True:
            pos = buf.find(needle, pos)
            if pos == -1:
                break
            if pos + 24 <= len(buf):
                vals = struct.unpack_from("<6I", buf, pos)
                if vals[0] == key and vals[3] == 2048 and vals[4] == 0x2DF83B87 and vals[5] == 2:
                    res.append((pos, vals))
            pos += 1
        return res

    f_budu = find_rows(out, 0x4309E344)
    f_ray = find_rows(out, 0x5AD782C9)
    f_bea = find_rows(out, BEAMER_CONTAINER)
    if len(f_budu) != 1 or f_budu[0][1] != BANK_ROW_BUDU:
        raise na.NativeError(f"budu BankSizes row unexpected after patch: {f_budu}")
    if len(f_ray) != 1 or f_ray[0][1] != BANK_ROW_RAY:
        raise na.NativeError(f"rayskiye BankSizes row unexpected after patch: {f_ray}")
    if len(f_bea) != 1 or f_bea[0][1] != BANK_ROW_BEAMER:
        raise na.NativeError(f"beamer BankSizes row unexpected after patch: {f_bea}")

    info = dict(
        sha256_before=sha(raw), sha256_after=sha(out),
        size_before=len(raw), size_after=len(out), size_delta=24,
        data_len_before=len(m.data), data_len_after=len(after.data),
        obj_off=o.off, obj_size_before=o.size, obj_size_after=o1.size,
        insert_at=insert_at, rows_before=BANK_ROW_COUNT_BEFORE, rows_after=BANK_ROW_COUNT_BEFORE + 1,
        new_row=dict(key=f"0x{BEAMER_CONTAINER:08x}", size=BEAMER_AWC_SIZE, loaded=BEAMER_AWC_SIZE,
                     field3=2048, field4=f"0x{0x2DF83B87:08x}", field5=2),
        beamer_row_file_offset=f_bea[0][0], budu_row_file_offset=f_budu[0][0],
        rayskiye_row_file_offset=f_ray[0][0],
        objects_shifted_after_insert=2, index_rebuilt_shift_24=True,
        tables_tail_unchanged=True, other_objects_unchanged=True,
    )
    return out, info


def check_beamer_awc(raw: bytes) -> dict:
    if len(raw) != BEAMER_AWC_SIZE or sha(raw) != BEAMER_AWC_SHA:
        raise na.NativeError(f"beamer_boy.awc asset mismatch: {len(raw)} B, {sha(raw)}")
    back = ma.parse_back(raw)
    if (back["cid"], back["ns"], back["blocks"], back["channels"], back["codec"]) != (
            BEAMER_AWC_CID, BEAMER_AWC_NS, 12, 2, 11):
        raise na.NativeError(f"beamer_boy.awc header unexpected: {back['cid']:#x}/{back['ns']}/{back['blocks']}")
    if len(back["markers"]) != 21:
        raise na.NativeError(f"beamer_boy.awc markers {len(back['markers'])} != 21")
    mk = [m for m in back["markers"] if m[0] == ma.MK_TRACKID]
    if len(mk) != 1:
        raise na.NativeError("beamer_boy.awc MK_TRACKID marker count != 1")
    tid = struct.unpack("<f", struct.pack("<I", mk[0][1]))[0]
    if tid != float(BEAMER_TRACKID):
        raise na.NativeError(f"beamer_boy.awc MK_TRACKID {tid} != {BEAMER_TRACKID}")
    beat = [(m[2] // 48, struct.unpack("<f", struct.pack("<I", m[1]))[0]) for m in back["markers"]
            if m[0] == ma.MK_BEAT]
    beat = [(ms, int(round(flag))) for ms, flag in beat]
    cue = beamer_cue_grid()
    if beat != cue:
        raise na.NativeError(f"beamer_boy.awc beat markers {beat} != cue grid {cue}")
    packets = b41.scan_packets(raw)
    if (packets["packets"], packets["min"], packets["max"], packets["unique"], packets["over_gate"],
            packets["pages_first_over_gate"], packets["blocks"], packets["ns"], packets["cid"]) != (
            9006, 640, 640, 1, 0, 0, 12, BEAMER_AWC_NS, BEAMER_AWC_CID):
        raise na.NativeError(f"beamer_boy.awc packet gate failed: {packets}")
    streams = na.parse_awc(raw, "beamer_boy.awc")
    if len(streams) != 1 or streams[0].sid != BEAMER_AWC_CID or streams[0].duration_ms != BEAMER_DURATION_MS:
        raise na.NativeError(f"beamer_boy.awc parse_awc unexpected: {streams}")
    return dict(
        sha256=BEAMER_AWC_SHA, size=BEAMER_AWC_SIZE, cid=f"0x{back['cid']:08x}", ns=back["ns"],
        duration_ms=streams[0].duration_ms, packets=packets["packets"], packet_size=packets["max"],
        blocks=back["blocks"], markers=len(back["markers"]), mk_trackid=tid, beat_markers=beat,
        table_channels=back["table_channels"], data_size=back["data_size"],
    )


def patch_labels(stage: Path) -> dict:
    lk = beamer_label_keys()
    per_loc = {}
    for loc in LOCALES:
        gpath = stage / trackid_rel(loc, "global.zldbmt.json")
        tpath = stage / trackid_rel(loc, "trackid.zldbmt.json")
        if not gpath.is_file() or not tpath.is_file():
            raise na.NativeError(f"{loc}: staged global/trackid label JSON missing")
        g = json.loads(gpath.read_text(encoding="utf-8"))
        t = json.loads(tpath.read_text(encoding="utf-8"))
        if not isinstance(g, dict) or not isinstance(t, dict):
            raise na.NativeError(f"{loc}: label JSON is not an object")
        if len(t) != SRC_TRACKID_KEYS or STOCK_TRACKID_CHECK_KEY not in t or "Good 4 U" not in str(t[STOCK_TRACKID_CHECK_KEY]):
            raise na.NativeError(f"{loc}: staged trackid.zldbmt shape unexpected ({len(t)} keys)")
        for k in OLD_TRACKID_LABELS:
            if k not in t or k not in g or t[k] != g[k] or not t[k]:
                raise na.NativeError(f"{loc}: previous label {k} missing or inconsistent")
        for k in (BEAMER_ARTIST_GLOBAL, "0x7D90A808", "0x3AB8B6E1"):
            if k not in g or not g[k]:
                raise na.NativeError(f"{loc}: global label {k} missing")
        if g[BEAMER_ARTIST_GLOBAL] != "POSHLAYA MOLLY":
            raise na.NativeError(f"{loc}: artist global label changed: {g[BEAMER_ARTIST_GLOBAL]!r}")
        artist = g[BEAMER_ARTIST_GLOBAL]
        new_g_entries = {
            BEAMER_TITLE_GLOBAL: BEAMER_TITLE_TEXT,
            "0x3A9C04A7": BEAMER_TITLE_TEXT,
            "0x479B9EAA": artist,
        }
        new_t_entries = {
            "0x3A9C04A7": BEAMER_TITLE_TEXT,
            "0x479B9EAA": artist,
        }
        if any(k in g for k in new_g_entries) or any(k in t for k in new_t_entries):
            raise na.NativeError(f"{loc}: beamer label keys already present (refusing overwrite)")
        if any(k in g for k in new_t_entries):
            raise na.NativeError(f"{loc}: beamer trackid keys already present in global")
        new_g = dict(sorted({**g, **new_g_entries}.items()))
        new_t = dict(sorted({**t, **new_t_entries}.items()))
        if len(new_g) != len(g) + 3 or any(new_g[k] != v for k, v in g.items()):
            raise na.NativeError(f"{loc}: global label merge lost entries")
        if len(new_t) != NEW_TRACKID_KEYS or any(new_t[k] != v for k, v in t.items()):
            raise na.NativeError(f"{loc}: trackid label merge lost entries")
        gpath.write_text(json.dumps(new_g, indent=2, ensure_ascii=False), encoding="utf-8")
        tpath.write_text(json.dumps(new_t, indent=2, ensure_ascii=False), encoding="utf-8")
        rb_g = json.loads(gpath.read_text(encoding="utf-8"))
        rb_t = json.loads(tpath.read_text(encoding="utf-8"))
        if rb_g != new_g or rb_t != new_t:
            raise na.NativeError(f"{loc}: label JSON disk read-back mismatch")
        per_loc[loc] = dict(trackid_keys=len(rb_t), global_keys=len(rb_g),
                            stock_7013S_preserved=rb_t[STOCK_TRACKID_CHECK_KEY],
                            beamer_title=rb_t["0x3A9C04A7"], beamer_artist=rb_t["0x479B9EAA"])
    return dict(
        locales=list(LOCALES), locale_count=len(LOCALES),
        added_global_keys=new_g_entries, added_trackid_keys=new_t_entries,
        trackid_keys=NEW_TRACKID_KEYS, trackid_keys_before=SRC_TRACKID_KEYS,
        stock_trackid_keys_preserved=1703, per_locale=per_loc,
    )


def build(src: Path, dst: Path) -> dict:
    src, dst = src.resolve(), dst.resolve()
    if dst.exists():
        raise na.NativeError(f"output already exists: {dst}")
    if WORK.resolve() not in dst.parents:
        raise na.NativeError("output must be under work/")
    if src == dst or src in dst.parents:
        raise na.NativeError("destination overlaps source staging")

    manifest = json.loads((src / MAN).read_text(encoding="utf-8-sig"))
    if manifest.get("version") != SRC_VERSION:
        raise na.NativeError(f"manifest version {manifest.get('version')} != {SRC_VERSION}")
    before_tree = b41.tree(src)
    if sorted(manifest["files"]) != sorted(k for k in before_tree if k != MAN):
        raise na.NativeError("source manifest files list does not match source staging tree")

    raw_sounds = (src / SOUNDS).read_bytes()
    raw_music = (src / MUSIC).read_bytes()
    raw_bank = (src / BANK_SIZES).read_bytes()
    raw_budu_awc = (src / AWC_BUDU).read_bytes()
    raw_ray_awc = (src / AWC_RAY).read_bytes()
    for label, raw, want_sha in (
        (SOUNDS, raw_sounds, SRC_SOUNDS_SHA),
        (MUSIC, raw_music, SRC_MUSIC_SHA),
        (BANK_SIZES, raw_bank, SRC_BANK_SHA),
        (AWC_BUDU, raw_budu_awc, SRC_BUDU_AWC_SHA),
        (AWC_RAY, raw_ray_awc, SRC_RAY_AWC_SHA),
    ):
        if sha(raw) != want_sha:
            raise na.NativeError(f"source file {label} SHA256 does not match verified v0.45.0")
    if (src / AWC_BEAMER).exists():
        raise na.NativeError("beamer AWC already present in source staging")
    raw_beamer_awc = BEAMER_ASSET.read_bytes()
    awc_info = check_beamer_awc(raw_beamer_awc)

    new_music, m_info = patch_music_common(raw_music)
    new_sounds, s_info = patch_sounds(raw_sounds)
    new_bank, b_info = patch_bank(raw_bank)

    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp_outer = Path(tempfile.mkdtemp(prefix="t_b46_outer_", dir=dst.parent))
    try:
        stage = tmp_outer / "copy"
        shutil.copytree(src, stage)
        (stage / SOUNDS).write_bytes(new_sounds)
        (stage / MUSIC).write_bytes(new_music)
        (stage / BANK_SIZES).write_bytes(new_bank)
        (stage / AWC_BEAMER).write_bytes(raw_beamer_awc)
        l_info = patch_labels(stage)

        manifest["version"] = DST_VERSION
        manifest["description"] = (
            "POSHLAYA MOLLY / session 116 / run 60: v0.45.0 + third track 'beamer_boy' + flags_byte=3 "
            "(live entry, cyclic playlist 1 budu -> 2 rayskiye -> 3 beamer -> 1). "
            "MUSIC: TL 0x0F1BFFD1 count 2 -> 3, row 3 at +0x54 = ext 98228 -> class-15 0x2852675A; "
            "new class-12 title 0xB417AB3E 'BEAMER BOY' (ext 98226), class-7 tags 0xE53E38CB (rayskiye, "
            "ext row 98213 repointed from shared 0x2EEBD017) and 0x95E3B5A7 (beamer, ext 98227), class-19 "
            "RTT_575808A4 0xC5EC0C89 {1,1,1006} and RTB_575808A4 0x6CA04A1D (7 cue entries from "
            "make_awc.cue_grid, identical to AWC beat markers); class-8 0x575808A4 ref via ext 98225 "
            "(kind 2); our class-16 0xEC536D31 flags_byte +0x184 2 -> 3 (bit1 random first track on empty "
            "history, bit0 sequential list[(i+1)%N] bypassing track_select). "
            "SOUNDS: appended class-8 0x575808A4 (duration 180094 ms, sref 198195) + leaf 0x42B453EF "
            "(container 0xB1FA7D86, wave 0x1C520DDD) at data 0x922ECB..0x922EF9; sref 198195 -> 198196; "
            "section 1 +0x922EEE (count 51815 -> 51816 -> bank id 4992); ext_rel +0x922EE8/0x922EF9/0x922EFD "
            "(363168 -> 363171); table1 count 4992 -> 4993 + name 'Core.RadioStation.flash_fm\\beamer_boy' "
            "(payload 250844 -> 250888). BANK SIZES: row 5957 key 0xB1FA7D86 size=loaded=6195696 (+24 B, "
            "count 5957 -> 5958; following objects shift +24). AWC: beamer_boy.awc (6 195 696 B, CBR 256k "
            "640 B x 9006, 12 blocks, 21 markers, MK_TRACKID 1006.0) added to flash_fm.rpf. LABELS: all 13 "
            "locales get global 0xB417AB3E='Beamer Boy', trackid 1006S=0x3A9C04A7 -> 'Beamer Boy' and "
            "1006A=0x479B9EAA -> 'POSHLAYA MOLLY' (trackid 1707 -> 1709 keys, stock 1703 preserved). "
            "Stock stations/shared objects untouched."
        )
        manifest["files"] = sorted(k for k in b41.tree(stage) if k != MAN)
        (stage / MAN).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        after_tree = b41.tree(stage)
        common = set(before_tree) & set(after_tree)
        changed = sorted(k for k in common if before_tree[k] != after_tree[k])
        added = sorted(set(after_tree) - set(before_tree))
        removed = sorted(set(before_tree) - set(after_tree))
        exp_changed = sorted(
            [SOUNDS, MUSIC, BANK_SIZES, MAN]
            + [trackid_rel(loc, "global.zldbmt.json") for loc in LOCALES]
            + [trackid_rel(loc, "trackid.zldbmt.json") for loc in LOCALES]
        )
        exp_added = [AWC_BEAMER]
        if changed != exp_changed or added != exp_added or removed != []:
            raise na.NativeError(f"unexpected tree diff: changed={changed} added={added} removed={removed}")
        if (after_tree[SOUNDS] != sha(new_sounds) or after_tree[MUSIC] != sha(new_music)
                or after_tree[BANK_SIZES] != sha(new_bank) or after_tree[AWC_BEAMER] != BEAMER_AWC_SHA):
            raise na.NativeError("staged payload sha mismatch after write")
        if sorted(manifest["files"]) != sorted(k for k in after_tree if k != MAN):
            raise na.NativeError("manifest files list mismatch with staged files")
        stage.rename(dst)
    except BaseException:
        _remove_tree_safely(tmp_outer, dst.parent, "t_b46_outer_")
        raise
    _remove_tree_safely(tmp_outer, dst.parent, "t_b46_outer_")

    return dict(
        status="STAGED_ONLY", src=str(src), dst=str(dst), version=DST_VERSION,
        changed=changed, added=added, removed=removed, files=len(after_tree),
        manifest_files_count=len(manifest["files"]),
        readback="PASS", tree_readback="PASS",
        source_sha256_verified=dict(
            sounds=SRC_SOUNDS_SHA, music=SRC_MUSIC_SHA, bank_sizes=SRC_BANK_SHA,
            budu_awc=SRC_BUDU_AWC_SHA, rayskiye_awc=SRC_RAY_AWC_SHA,
        ),
        budu_awc_unchanged=True, rayskiye_awc_unchanged=True,
        beamer_awc=awc_info,
        music=m_info, sounds=s_info, bank=b_info, labels=l_info,
        run60_observables=[
            "O1/flags=3: after the first commit (0x1733E70) the engine takes the sequential path in "
            "0x245E880 (no track_select for NEXT): 1 budu -> 2 rayskiye -> 3 beamer -> 1 budu, including "
            "after kill(7) EOF; no entries=0 stall (track_select entries=0 should not be needed for "
            "NEXT selection; only the first pick on empty history uses 0x1140970 via bit 1).",
            "Tags: titles 0x7D90A808 / 0x3AB8B6E1 / 0xB417AB3E point to distinct class-7 objects "
            "0x2EEBD017 / 0xE53E38CB / 0x95E3B5A7 (all text 'POSHLAYA MOLLY') -> pointer tag filter "
            "cannot reject our own tracks against each other.",
            "Track 3: beamer_boy plays on Opus CBR 256k 640 B packets, 180.094 s, -10.3 LUFS; bank id "
            "4992 (0x1380) in probe p1c0; HUD title 'Beamer Boy' + artist 'POSHLAYA MOLLY' (keys "
            "0x3A9C04A7 / 0x479B9EAA), trackid 1006 in RTT 0xC5EC0C89 and AWC MK_TRACKID 1006.0.",
            "No regression: program 100% music (0x2be42a81), type=3 silent, stock stations untouched.",
        ],
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, required=True, help="source v0.45.0 staging directory (local-only)")
    ap.add_argument("--dst", type=Path, default=WORK / "build" / "staging-v0.46.0")
    ap.add_argument("--report", type=Path, default=WORK / "build" / "build-v0.46.0-report.json")
    a = ap.parse_args()
    info = build(a.src, a.dst)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(info, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(f"STAGED {info['dst']} v{info['version']}")
    print(f"  changed: {len(info['changed'])} files; added: {len(info['added'])} files; removed: {len(info['removed'])}")
    print(f"  manifest files: {info['manifest_files_count']}; trackid keys/locale: {info['labels']['trackid_keys']}")
    print(f"  music: TL {info['music']['tl_count_before']} -> {info['music']['tl_count_after']} "
          f"flags {info['music']['flags_byte_before']} -> {info['music']['flags_byte_after']} "
          f"data +{info['music']['data_delta']} B, file {info['music']['size_delta']:+d} B")
    print(f"  sounds: sec1 {info['sounds']['sec1_count_before']} -> {info['sounds']['sec1_count_after']}, "
          f"beamer bank id {info['sounds']['beamer_bank_id']}, table1 {info['sounds']['table1_count_after']}")
    print(f"  bank: rows {info['bank']['rows_before']} -> {info['bank']['rows_after']}")
    print(f"report: {a.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
