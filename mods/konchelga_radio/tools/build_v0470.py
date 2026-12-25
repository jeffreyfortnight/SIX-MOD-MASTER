#!/usr/bin/env python3
"""Build v0.47.0 for run 61 (session 117): POSHLAYA MOLLY unchanged + new station MOBLAND (3 tracks).

Built on top of a local verified v0.46.0 staging (--src, run 60 CLOSED VALID; requires local
mobland_*.awc assets, not stored in git). Also imported as a helper module by editor_build.py.
Stock stations and shared stock objects are NOT modified; POSHLAYA MOLLY (0xEC536D31) and its
tracklist 0x0F1BFFD1 and its 3 tracks are NOT modified either (byte-identical in music_common).
Data-only, native engine.

Why Mobland tests two things at once (run 61, session 117):
  1. Second custom radio station end-to-end: class-16 clone registered in class-14 (142 -> 143 refs),
     own class-17 direct tracklist (3 tracks), own sounds (3 class-8 + 3 leaves, bank ids 4993..4995),
     own BankSizes rows, table1 names 4993..4995, labels in 13 locales, radiostationmetadata.zmt
     (25 -> 26 items), ttdb_ui icon radio_mobland.png. Tests UI radio wheel capacity (stock atArray 25/25).
  2. Fresh-history station behavior vs startup anomaly: Mobland has a brand-new station hash
     0x657C50D8 (no prior history ring from runs 59/60) and flags_byte=3 (inherited from our station 1
     clone), with 3 distinct class-7 tag objects (artist texts FONTAINES D.C. / THE YOUNG DUBLINERS /
     IGGY POP) so the pointer tag filter (desc+0x38 = 6) cannot reject any Mobland track.
     POSHLAYA MOLLY is intentionally kept byte-identical to v0.46.0 so run 61 also measures station 1
     on re-tune with its existing history/flags.

1. MUSIC (`music_common`, schema 86, 721304c4e3b39fd6):
   - class-14 0x14DA885C: b[5] 142 -> 143, append ext row 98242 -> Mobland class-16 0x657C50D8 at
     entry 142 (insert 4 B at insert_at = c14.off + 576 = 0x11201C); all index offsets >= insert_at
     shift +4, all ext_rel file offsets >= shift_at = 8 + insert_at shift +4, plus new file offset
     shift_at appended; sorted. Class-14 size 576 -> 580.
   - 17 appended 4-aligned objects (1484 B appended AFTER the 4-byte insert, so all appended offsets
     are final): per Mobland track i in 0..2 -> tag class-7 (76 B, own artist text), title class-12
     (108 B, +0x64 -> tag ext row 98235+i), track class-15 (20 B, +0x0C -> sound ext row 98229+i,
     +0x10 -> title ext row 98232+i), RTT class-19 (20 B, {1, 1, trackid}), RTB class-19 (68 B, 7 cue
     entries = make_awc.cue_grid == AWC beat markers); then Mobland TL (200 B clone of 0x0F1BFFD1:
     rows +0x4C/+0x50/+0x54 = [98238, 98239, 98240], +0x5C = 0x657C50D8, +0x60 = 25000, +0x94 = 98241,
     12 source reloc offsets remapped) and Mobland class-16 (408 B clone of 0xEC536D31: +0x08 =
     0x657C50D8, +0x0C = 25000, 19 slot first words = 98241, 47 source reloc offsets remapped).
   - ext: 14 new rows appended at 98229..98242 (98229..98231 sound kind 2, 98232..98234 title kind 4,
     98235..98237 tag kind 4, 98238..98240 track kind 4, 98241 Mobland TL, 98242 Mobland station).
     No old ext row modified.
   - ext_rel: +69 file offsets (1 from class-14 entry 142 + 12 Mobland TL + 47 Mobland class-16 +
     3*3 track/title refs = 68 from new objects) -> 599107 -> 599176.
   - data delta = 4 + 1484 = 1488 B (0x6D1538 -> 0x6D1B08); index 86734 -> 86751; file delta = +2012 B.
   - Every existing object (including OUR_STATION 0xEC536D31 and OUR_TL 0x0F1BFFD1) is byte-identical
     in content (only objects at/after insert_at move +4 in data offset); tables and sections verbatim.

2. SOUNDS (`sounds_common`, schema 166, eea904bacae41bbe):
   - Append 3 pairs (class-8 25 B + leaf 21 B = 46 B each, 138 B total) at data 0x922EF9..0x922F83.
     Class-8 duration = 264824 / 191913 / 300141 ms, sref row = 198196 / 198197 / 198198.
     Leaf container = joaat("core.radiostation.flash_fm/<stream>") = 0xBA0E6C42 / 0xFEA5F498 / 0x4A1B5BC6,
     wave = joaat("<stream>") = 0xF324B741 / 0x81CC3168 / 0x2917F141 (== AWC cid),
     shared def rows (177187, 177188).
   - sref: +3 rows (leaf hash, 2) at 198196..198198 -> count 198196 -> 198199 (sref offsets shift +12
     because section 1 grows by 12 B before it).
   - section 1: append file offsets 8+L_k+2 = [0x922F1C, 0x922F4A, 0x922F78] -> count 51816 -> 51819,
     all existing bank ids 0..4992 unchanged, new container bank ids 4993, 4994, 4995.
   - ext_rel: +9 file offsets (8+S_k+21, 8+L_k+13, 8+L_k+17) -> count 363171 -> 363180.
   - table 1: 3 new names "Core.RadioStation.flash_fm\\<stream>" appended at indices 4993, 4994, 4995
     (count 4993 -> 4996), payload 250888 -> 251036 B, re-encoded with b43 codec.

3. BANK SIZES (`85428c98e5b4a8a6`, schema 26, obj 0xDB84788C class 27):
   - Append 3 rows at indices 5958..5960 (insert_at = bo.off + bo.size, +72 B): sizes 9112064, 6603248,
     10326544; count 5958 -> 5961, size 143004 -> 143076; following index offsets shift +72.

4. AWC + ICON + ZMT + LABELS:
   - 3 new AWCs copied from mods/konchelga_radio/assets/audio/mobland_*.awc to flash_fm.rpf (sha gated).
   - Icon mods/konchelga_radio/assets/icons/icon-mobland.png copied to
     data/ttdb/ui/ttdb_ui.ttpf/radio_mobland.png (vicerpf name64 texture key 0x9854bafe287adcc5).
   - ZMT data.rpf/data/audio/radiostationmetadata.zmt rebuilt deterministically via vicerpf mod pack
     from fresh stock XML (24 items) + station 1 item + Mobland item -> 26 items, 2432 B, sha256 pinned
     (equals assets/data/radiostationmetadata.zmt; round-trip proven against staged v0.46.0 ZMT).
   - Labels in all 13 locales: trackid +6 keys (1008S/A, 1010S/A, 1012S/A) -> 1715 keys; global +10 keys
     (6 S/A + 3 title-hash keys + station key 0x657C50D8 = "MOBLAND") -> 36909 keys.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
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
import build_v0460 as b46  # noqa: E402
import make_awc as ma  # noqa: E402
import native_author as na  # noqa: E402

SOUNDS = b46.SOUNDS
MUSIC = b46.MUSIC
BANK_SIZES = b46.BANK_SIZES
MAN = b46.MAN
ZMT_REL = "data.rpf/data/audio/radiostationmetadata.zmt"
ICON_ST1_REL = "data/ttdb/ui/ttdb_ui.ttpf/radio_konchelga_fm.png"
ICON_MOB_REL = "data/ttdb/ui/ttdb_ui.ttpf/radio_mobland.png"
AWC_DIR_REL = "audio.rpf/sfx/core.radiostation.flash_fm.rpf"
AWC_BUDU = b46.AWC_BUDU
AWC_RAY = b46.AWC_RAY
AWC_BEAMER = b46.AWC_BEAMER

SRC_VERSION = "0.46.0"
DST_VERSION = "0.47.0"
SRC_SOUNDS_SHA = "21b400664e91f5a838abb45685037e43e2ba6df387c21fed0dab0636f93efc32"
SRC_MUSIC_SHA = "f3ab51b2a1b785fed7bf1352c02f838b7ff9f222708dc0953ccc360a96e90213"
SRC_BANK_SHA = "8b7200677dbb8e7416cd1a9cd46c22595cf94cf8b6174b152dcbb15a298d420c"
SRC_BUDU_AWC_SHA = "9eec87db86da98fce642180161b62457b23710eec88ca44d12e46f7c2f134152"
SRC_RAY_AWC_SHA = "3da2be11f2fab1b82d7212089e56ca818972ff32e7252b8191311c1a060d37f6"
SRC_BEAMER_AWC_SHA = "e4dc94a78af04b97e13988cc9c0c4df24940bb061844e0fa8a9ddc568393c519"
SRC_ZMT_SHA = "bf5482c6e39b708bc742b1c830b73b8bbdf6392c1adff3d459c0ae9f7b3a3dd0"
SRC_ICON_ST1_SHA = "358dbb2867f1cafe1e9e0b26fad14c3f3b3635a56bc43dd1b5793512695d8c92"

MOB_ICON_ASSET = MOD / "assets/icons/icon-mobland.png"
MOB_ICON_SHA = "9dfee776f83812cdca48313d91fc301a8f0730bcb689e75c2f9c67220abb2d01"
MOB_ICON_SIZE = 92196
ZMT_ASSET = MOD / "assets/data/radiostationmetadata.zmt"
ZMT_V0470_SHA = "5a207de23cc5d6a275e492599eac05d439a41e97fceca5bf24b26f9d73a4a8c7"
ZMT_V0470_SIZE = 2432

VICERPF = WORK / "vicerpf-src/target/release/vicerpf.exe"
GAME_DIR = Path(r"C:/unreal_project/jeff_alpha_project")

# ---- station / TL constants --------------------------------------------------
ST1_STATION = 0xEC536D31
ST1_TL = 0x0F1BFFD1
ST1_TL_ROW = 98221
ST1_ST_ROW = 98222
ST1_NAME64 = 0x0F1BD6BE66F3A428
MUSIC_CAT = 0x2BE42A81

MOB_STATION = 0x657C50D8  # joaat("radio_mobland")
MOB_TL = 0x45E3F4FD       # joaat("mobland_music_tracklist")
MOB_NAME64 = 0x9854BAFE287ADCC5
MOB_WHEEL_POS = 25000     # 0x61A8 (station 1 is 24000; stock max is 23000, Radio Off 99000)
MOB_LABEL_KEY = "0x657C50D8"
MOB_LABEL_TEXT = "MOBLAND"

CLASS14_HASH = 0x14DA885C
CLASS14_SIZE_BEFORE = 576
CLASS14_COUNT_BEFORE = 142
CLASS14_SIZE_AFTER = 580
CLASS14_COUNT_AFTER = 143

# ext rows in v0.46.0 (all unchanged in v0.47.0)
EXT_BASE = 98229          # 14 appended rows 98229..98242
EXT_SOUND_ROWS = [98229, 98230, 98231]
EXT_TITLE_ROWS = [98232, 98233, 98234]
EXT_TAG_ROWS = [98235, 98236, 98237]
EXT_TRACK_ROWS = [98238, 98239, 98240]
MOB_TL_EXT_ROW = 98241
MOB_ST_EXT_ROW = 98242
SRC_MUSIC_EXT_COUNT = 98229
NEW_MUSIC_EXT_COUNT = 98243

SHARED_CAT_ROW = 178
SILENT_PAIR_ROW = 10485
CLASS30_ROW = 98224

TAG_SIZE = b46.TAG_SIZE
TITLE_SIZE = b46.TITLE_SIZE
TRACK_SIZE = b46.TRACK_SIZE
META19_SIZE = b46.META19_SIZE
RTB_SIZE = b46.RTB_SIZE
TL_SIZE = 200
ST_SIZE = 408

SRC_MUSIC_DATA_LEN = 0x6D1538
MOB_TRACK_OBJ_BYTES = 3 * (TAG_SIZE + TITLE_SIZE + TRACK_SIZE + META19_SIZE + RTB_SIZE)  # 876
MUSIC_APPEND_BYTES = MOB_TRACK_OBJ_BYTES + TL_SIZE + ST_SIZE                              # 1484
MUSIC_DATA_DELTA = 4 + MUSIC_APPEND_BYTES                                                  # 1488
NEW_MUSIC_DATA_LEN = SRC_MUSIC_DATA_LEN + MUSIC_DATA_DELTA                                  # 0x6D1B08
SRC_MUSIC_OBJECTS = 86734
NEW_MUSIC_OBJECTS = 86751
SRC_MUSIC_EXT_REL_COUNT = 599107
NEW_MUSIC_EXT_REL_COUNT = 599176
MUSIC_FILE_DELTA = MUSIC_DATA_DELTA + 17 * 8 + 14 * 8 + 69 * 4                             # 2012

# Mobland tracks (order = TL order: starburster -> foggy_dew -> lust_for_life)
MOB_TRACKS = [
    dict(
        key="starburster", stream="mobland_starburster",
        track_label="mobland_track_starburster", tag_label="mobland_tag_starburster",
        sound_label="mobland_sound_starburster",
        title_text="STARBURSTER", tag_text="FONTAINES D.C.",
        track_hash=0x034A3480, title_hash=0xD6B3D465, tag_hash=0x3257A260,
        sound_hash=0x1CC30012, leaf_hash=0xE7003B03, rtt_hash=0x31E8B647, rtb_hash=0xD7E1440A,
        trackid=1008, s_text="Starburster", a_text="Fontaines D.C.",
        s_key="0x8B7D242C", a_key="0x09C2A04D",
        awc_sha="7d3f63ba20bf88fa5d97bbac81c7c4db789a142035c93f3bae343551ed58bbee",
        awc_size=9112064, cid=0x1324B741, ns=25423064, dur_ms=264824,
        blocks=18, packets=13242, markers=21, bank_id=4993,
        cue=[(2661, 32), (38141, 80), (83293, 32), (118774, 112), (181968, 16), (200049, 113), (263827, 2)],
    ),
    dict(
        key="foggy_dew", stream="mobland_foggy_dew",
        track_label="mobland_track_foggy_dew", tag_label="mobland_tag_foggy_dew",
        sound_label="mobland_sound_foggy_dew",
        title_text="THE FOGGY DEW", tag_text="THE YOUNG DUBLINERS",
        track_hash=0x61C25322, title_hash=0xB392D9E4, tag_hash=0xD8C0DBF3,
        sound_hash=0xEDF1E44E, leaf_hash=0x188EF379, rtt_hash=0x8E9BBC0B, rtb_hash=0xA491877E,
        trackid=1010, s_text="The Foggy Dew", a_text="The Young Dubliners",
        s_key="0x6D26F1BF", a_key="0xDDC652DC",
        awc_sha="15ac058af16d3756fcc2366ac5eaf9ead826e9ab1257f527c0700a108c87a64e",
        awc_size=6603248, cid=0x01CC3168, ns=18423642, dur_ms=191913,
        blocks=13, packets=9596, markers=21, bank_id=4994,
        cue=[(1928, 32), (27640, 80), (60361, 32), (86073, 112), (131869, 16), (144972, 113), (191191, 2)],
    ),
    dict(
        key="lust_for_life", stream="mobland_lust_for_life",
        track_label="mobland_track_lust_for_life", tag_label="mobland_tag_lust_for_life",
        sound_label="mobland_sound_lust_for_life",
        title_text="LUST FOR LIFE (THE PRODIGY REMIX)", tag_text="IGGY POP",
        track_hash=0x727BC545, title_hash=0x77699C8A, tag_hash=0xB1E2A0F4,
        sound_hash=0x62064363, leaf_hash=0xCFBFD04D, rtt_hash=0xA1EF0D48, rtb_hash=0xD3950662,
        trackid=1012, s_text="Lust for Life (The Prodigy Remix)", a_text="Iggy Pop",
        s_key="0xB043F5B8", a_key="0x02B41A77",
        awc_sha="6ff7e4a8e903ea2f3d618a6eb54a84fced7cf1d89e65cd658c2b76db01e76f6c",
        awc_size=10326544, cid=0x0917F141, ns=28813550, dur_ms=300141,
        blocks=20, packets=15008, markers=21, bank_id=4995,
        cue=[(3016, 32), (43227, 80), (94401, 32), (134614, 112), (206236, 16), (226728, 113), (299012, 2)],
    ),
]

LOCALES = b45.LOCALES

# ---- sounds_common -----------------------------------------------------------
SHARED_DEF_ROWS = b46.SHARED_DEF_ROWS
SRC_SOUNDS_DATA_LEN = 0x922EF9
NEW_SOUNDS_DATA_LEN = 0x922F83
SRC_SOUNDS_OBJECTS = 242005
NEW_SOUNDS_OBJECTS = 242011
SRC_SREF_COUNT = 198196
NEW_SREF_COUNT = 198199
MOB_SREF_ROWS = [198196, 198197, 198198]
SRC_SOUNDS_EXT_REL_COUNT = 363171
NEW_SOUNDS_EXT_REL_COUNT = 363180
SRC_SEC1_COUNT = 51816
NEW_SEC1_COUNT = 51819
SEC1_LAST_BEFORE = 0x922EEE
T1_COUNT_OLD = 4993
T1_COUNT_NEW = 4996
T1_LEN_OLD = 250892
T1_PAYLOAD_OLD = 250888
T1_STRINGS_OLD = 230916

# ---- BankSizes ---------------------------------------------------------------
BANK_OBJ = b46.BANK_OBJ
BANK_ROW_COUNT_BEFORE = 5958
BANK_ROW_COUNT_AFTER = 5961
BANK_OBJ_SIZE_BEFORE = 143004
BANK_OBJ_SIZE_AFTER = 143076

# ---- labels ------------------------------------------------------------------
SRC_TRACKID_KEYS = 1709
NEW_TRACKID_KEYS = 1715
# measured in v0.46.0 staging: trackid is 1709 in all 13 locales; global differs per locale
SRC_GLOBAL_KEYS_BY_LOC = {
    "american": 36899, "brazilian": 36840, "chinesesimp": 36899, "chinesetrad": 36725,
    "french": 36645, "german": 36719, "italian": 36244, "japanese": 36839, "korean": 36828,
    "mexican": 36837, "polish": 36674, "russian": 36218, "spanish": 36722,
}
NEW_GLOBAL_KEYS_BY_LOC = {k: v + 10 for k, v in SRC_GLOBAL_KEYS_BY_LOC.items()}
SRC_GLOBAL_KEYS = 36899
NEW_GLOBAL_KEYS = 36909
STOCK_TRACKID_CHECK_KEY = b46.STOCK_TRACKID_CHECK_KEY


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def trackid_rel(loc: str, entry: str) -> str:
    return f"data.rpf/data/lang/{loc}_final.rpf/{entry}"


def awc_rel(stream: str) -> str:
    return f"{AWC_DIR_REL}/{stream}.awc"


def mob_container(stream: str) -> int:
    return na.joaat("core.radiostation.flash_fm/" + stream)


def mob_wave(stream: str) -> int:
    return na.joaat(stream)


def mob_t1_name(stream: str) -> bytes:
    return ("Core.RadioStation.flash_fm\\" + stream).encode("ascii")


def mob_cue_grid(t: dict) -> list[tuple[int, int]]:
    dur_ms = (t["ns"] // 2) * 1000.0 / 48000.0
    return list(ma.cue_grid(dur_ms))


def verify_static_constants() -> None:
    if na.joaat("radio_mobland") != MOB_STATION or na.joaat("mobland_music_tracklist") != MOB_TL:
        raise na.NativeError("Mobland station/TL hash constant mismatch")
    if na.joaat("radio_konchelga_fm") != ST1_STATION or na.joaat("konchelga_fm_music_tracklist") != ST1_TL:
        raise na.NativeError("Station-1 hash constant mismatch")
    if len(set([ST1_STATION, MOB_STATION, ST1_TL, MOB_TL])) != 4:
        raise na.NativeError("station/TL hashes are not distinct")
    tag_hashes = []
    for t in MOB_TRACKS:
        if na.joaat(t["track_label"]) != t["track_hash"]:
            raise na.NativeError(f"{t['key']}: track hash mismatch")
        if na.joaat(t["title_text"]) != t["title_hash"]:
            raise na.NativeError(f"{t['key']}: title hash mismatch")
        if na.joaat(t["tag_label"]) != t["tag_hash"]:
            raise na.NativeError(f"{t['key']}: tag hash mismatch")
        if na.joaat(t["sound_label"]) != t["sound_hash"]:
            raise na.NativeError(f"{t['key']}: sound hash mismatch")
        if na.joaat(t["sound_label"] + "__wave") != t["leaf_hash"]:
            raise na.NativeError(f"{t['key']}: leaf hash mismatch")
        if na.joaat("RTT_%08X" % t["sound_hash"]) != t["rtt_hash"]:
            raise na.NativeError(f"{t['key']}: RTT hash mismatch")
        if na.joaat("RTB_%08X" % t["sound_hash"]) != t["rtb_hash"]:
            raise na.NativeError(f"{t['key']}: RTB hash mismatch")
        if (mob_wave(t["stream"]) & 0x1FFFFFFF) != t["cid"]:
            raise na.NativeError(f"{t['key']}: wave/cid mismatch")
        if mob_cue_grid(t) != t["cue"]:
            raise na.NativeError(f"{t['key']}: cue grid mismatch")
        ks = f"0x{na.joaat(str(t['trackid']) + 'S'):08X}"
        ka = f"0x{na.joaat(str(t['trackid']) + 'A'):08X}"
        if (ks, ka) != (t["s_key"], t["a_key"]):
            raise na.NativeError(f"{t['key']}: label keys mismatch ({ks}, {ka})")
        tag_hashes.append(t["tag_hash"])
    if len(set(tag_hashes)) != 3 or ST1_STATION in tag_hashes:
        raise na.NativeError("Mobland tag object hashes are not pairwise distinct")


def _rotl64(x: int, r: int) -> int:
    return ((x << r) | (x >> (64 - r))) & 0xFFFFFFFFFFFFFFFF


def _fmix64(k: int) -> int:
    m = 0xFFFFFFFFFFFFFFFF
    k ^= k >> 33
    k = (k * 0xFF51AFD7ED558CCD) & m
    k ^= k >> 33
    k = (k * 0xC4CEB9FE1A85EC53) & m
    k ^= k >> 33
    return k


def name64(s: str) -> int:
    """MurmurHash3 x64_128 low 64 bits, seed 0, of lowercase ASCII (vicerpf core/src/hash.rs)."""
    data = s.lower().encode("ascii")
    c1, c2 = 0x87C37B91114253D5, 0x4CF5AD432745937F
    mask = 0xFFFFFFFFFFFFFFFF
    h1 = h2 = 0
    blocks = len(data) // 16
    for i in range(blocks):
        k1 = int.from_bytes(data[i * 16:i * 16 + 8], "little")
        k2 = int.from_bytes(data[i * 16 + 8:i * 16 + 16], "little")
        h1 ^= (_rotl64((k1 * c1) & mask, 31) * c2) & mask
        h1 = (_rotl64(h1, 27) + h2) & mask
        h1 = (h1 * 5 + 0x52DCE729) & mask
        h2 ^= (_rotl64((k2 * c2) & mask, 33) * c1) & mask
        h2 = (_rotl64(h2, 31) + h1) & mask
        h2 = (h2 * 5 + 0x38495AB5) & mask
    tail = data[blocks * 16:]
    k1 = k2 = 0
    for i, b in enumerate(tail):
        if i < 8:
            k1 |= b << (8 * i)
        else:
            k2 |= b << (8 * (i - 8))
    if len(tail) > 8:
        h2 ^= (_rotl64((k2 * c2) & mask, 33) * c1) & mask
    if tail:
        h1 ^= (_rotl64((k1 * c1) & mask, 31) * c2) & mask
    ln = len(data)
    h1 ^= ln
    h2 ^= ln
    h1 = (h1 + h2) & mask
    h2 = (h2 + h1) & mask
    h1 = _fmix64(h1)
    h2 = _fmix64(h2)
    return (h1 + h2) & mask


ZMT_ITEM_TMPL = ('    <Item type="_0x12ABB913">\n'
                 '      <_0x20B11317>0x{hash:08X}</_0x20B11317>\n'
                 '      <_0x93A9CD4C>0x{hash:08X}</_0x93A9CD4C>\n'
                 '      <_0xC458D70E hex="1">{n64le}</_0xC458D70E>\n'
                 '      <_0x706A1287>0x00000000</_0x706A1287>\n'
                 '    </Item>\n')


def _run_vicerpf(args: list[str]) -> bytes:
    r = subprocess.run([str(VICERPF)] + args, capture_output=True, timeout=180)
    if r.returncode != 0:
        raise na.NativeError(f"vicerpf failed ({args}): rc={r.returncode} "
                             f"{r.stderr.decode('utf-8', 'replace')[-400:]}")
    return r.stdout


def build_zmt_bytes(vicerpf: Path = VICERPF, game_dir: Path = GAME_DIR) -> tuple[bytes, dict]:
    """Rebuild radiostationmetadata.zmt from fresh stock XML + station 1 + Mobland items.

    Also proves the vicerpf round-trip by building the 25-item (station 1 only) variant and asserting
    byte equality with SRC_ZMT_SHA (staged v0.46.0 ZMT).
    """
    global VICERPF
    old_v = VICERPF
    VICERPF = vicerpf
    WORK.mkdir(parents=True, exist_ok=True)
    tmp_root = Path(tempfile.mkdtemp(prefix="zmt_b47_", dir=WORK))
    try:
        exe = game_dir / "game_scarlett_master.exe"
        game_arg = game_dir.as_posix()
        exe_arg = exe.as_posix()
        stock_dir = tmp_root / "stock_xml"
        _run_vicerpf(["convert", "--exe", exe_arg,
                      f"{game_arg}/data.rpf/data/audio/radiostationmetadata.zmt", "-o", str(stock_dir)])
        xml_path = stock_dir / "data.rpf/data/audio/radiostationmetadata.zmt.xml"
        if not xml_path.is_file():
            raise na.NativeError("stock ZMT convert did not produce XML")
        stock_xml = xml_path.read_text(encoding="utf-8")
        if '<_0x161DDBB0 n="24">' not in stock_xml:
            raise na.NativeError("stock ZMT XML does not have expected 24 items")

        s1 = (ST1_STATION, ST1_NAME64)
        s2 = (MOB_STATION, MOB_NAME64)
        if name64("radio_konchelga_fm") != ST1_NAME64 or name64("radio_mobland") != MOB_NAME64:
            raise na.NativeError("name64 self-check failed")

        def pack_variant(tag: str, items: list[tuple[int, int]]) -> bytes:
            src = tmp_root / f"src_{tag}"
            out = tmp_root / f"out_{tag}"
            ex = tmp_root / f"ex_{tag}"
            audio = src / "data.rpf/data/audio"
            audio.mkdir(parents=True)
            xml = stock_xml.replace('<_0x161DDBB0 n="24">', f'<_0x161DDBB0 n="{24 + len(items)}">')
            add = "".join(ZMT_ITEM_TMPL.format(hash=h, n64le=struct.pack("<Q", n64).hex())
                          for h, n64 in items)
            xml = xml.replace("  </_0x161DDBB0>", add + "  </_0x161DDBB0>")
            (audio / "radiostationmetadata.zmt.xml").write_text(xml, encoding="utf-8")
            _run_vicerpf(["mod", "pack", game_arg, str(src), "--out", str(out), "--layer", "vodka"])
            packed = out / "data.rpf"
            if not packed.is_file():
                raise na.NativeError(f"{tag}: mod pack did not produce data.rpf archive file")
            _run_vicerpf(["--exe", exe_arg, "extract", str(packed), "-o", str(ex)])
            zp = ex / "data.rpf/data/audio/radiostationmetadata.zmt"
            if not zp.is_file():
                raise na.NativeError(f"{tag}: extracted ZMT missing")
            return zp.read_bytes()

        z25 = pack_variant("s1", [s1])
        if sha(z25) != SRC_ZMT_SHA:
            raise na.NativeError("25-item ZMT round-trip does not reproduce staged v0.46.0 ZMT")
        z26 = pack_variant("s1s2", [s1, s2])
        if len(z26) != ZMT_V0470_SIZE or sha(z26) != ZMT_V0470_SHA:
            raise na.NativeError(f"26-item ZMT hash/size mismatch: {len(z26)} {sha(z26)}")
        if ZMT_ASSET.is_file() and ZMT_ASSET.read_bytes() != z26:
            raise na.NativeError("rebuilt 26-item ZMT differs from assets/data/radiostationmetadata.zmt")
        info = dict(
            roundtrip_25_matches_v0460=True, size=len(z26), sha256=sha(z26),
            stock_items=24, items_before=25, items_after=26,
            stations=[dict(hash=f"0x{ST1_STATION:08x}", name64=f"0x{ST1_NAME64:016x}"),
                      dict(hash=f"0x{MOB_STATION:08x}", name64=f"0x{MOB_NAME64:016x}")],
            equals_repo_asset=(ZMT_ASSET.read_bytes() == z26) if ZMT_ASSET.is_file() else None,
        )
        return z26, info
    finally:
        VICERPF = old_v
        b46._remove_tree_safely(tmp_root, WORK, "zmt_b47_")


def build_tag_bytes_for(text: bytes) -> bytes:
    if len(text) > 60 or b"\x00" in text:
        raise na.NativeError(f"tag text too long or contains NUL: {text!r}")
    b = bytearray(TAG_SIZE)
    b[0] = 7
    b[1:5] = b"\xaa\xaa\xaa\xaa"
    b[5:5 + len(text)] = text
    return bytes(b)


def ext_rows_plan() -> list[tuple[int, int]]:
    plan = []
    for t in MOB_TRACKS:
        plan.append((t["sound_hash"], 2))
    for t in MOB_TRACKS:
        plan.append((t["title_hash"], 4))
    for t in MOB_TRACKS:
        plan.append((t["tag_hash"], 4))
    for t in MOB_TRACKS:
        plan.append((t["track_hash"], 4))
    plan.append((MOB_TL, 4))
    plan.append((MOB_STATION, 4))
    if len(plan) != 14:
        raise na.NativeError("ext plan length != 14")
    return plan


def patch_music_common(raw: bytes) -> tuple[bytes, dict]:
    verify_static_constants()
    m = na.Meta(raw, "v0.46.0-music")
    if m.schema != na.SCHEMA_MUSIC:
        raise na.NativeError(f"expected schema 86 music_common, got {m.schema}")
    if (len(m.data), len(m.objects), len(m.ext), len(m.ext_rel)) != (
            SRC_MUSIC_DATA_LEN, SRC_MUSIC_OBJECTS, SRC_MUSIC_EXT_COUNT, SRC_MUSIC_EXT_REL_COUNT):
        raise na.NativeError(f"unexpected music shape: data={len(m.data):#x} obj={len(m.objects)} "
                             f"ext={len(m.ext)} rel={len(m.ext_rel)}")
    if len(set(m.ext_rel)) != len(m.ext_rel) or m.ext_rel != sorted(m.ext_rel):
        raise na.NativeError("source music ext_rel not strictly sorted unique")

    st = m.objects[m.by_hash[ST1_STATION]]
    tl = m.objects[m.by_hash[ST1_TL]]
    c14 = m.objects[m.by_hash[CLASS14_HASH]]
    if (st.cls, st.size, st.off % 4) != (16, 408, 0) or (tl.cls, tl.size) != (17, 200):
        raise na.NativeError("station-1 class-16/TL shape changed")
    if (c14.cls, c14.size) != (14, CLASS14_SIZE_BEFORE) or m.data[c14.off + 5] != CLASS14_COUNT_BEFORE:
        raise na.NativeError(f"class-14 shape changed: cls={c14.cls} size={c14.size} b5={m.data[c14.off+5]}")

    bst = m.obj_bytes(st)
    btl = m.obj_bytes(tl)
    if struct.unpack_from("<I", bst, 0x38)[0] != 6 or struct.unpack_from("<I", bst, 0x3C)[0] != 19:
        raise na.NativeError("station-1 +0x38/+0x3C unexpected")
    if struct.unpack_from("<I", bst, 0x124)[0] != 10:
        raise na.NativeError("station-1 pair count != 10")
    if any(struct.unpack_from("<II", bst, 0x128 + 8 * i) != (SHARED_CAT_ROW, SILENT_PAIR_ROW)
           for i in range(10)):
        raise na.NativeError("station-1 pairs not all (178, 10485)")
    if (struct.unpack_from("<I", bst, 0x178)[0] != 1
            or struct.unpack_from("<III", bst, 0x17C) != (SHARED_CAT_ROW, 64, 3)
            or struct.unpack_from("<I", bst, 0x184)[0] != 3):
        raise na.NativeError("station-1 inline flags not {1: {178, 64, 3}}")
    if struct.unpack_from("<I", bst, 0x18)[0] != CLASS30_ROW or struct.unpack_from("<I", bst, 0x0C)[0] != 24000:
        raise na.NativeError("station-1 +0x18/+0x0C unexpected")
    if btl[1] != 0x04 or struct.unpack_from("<III", btl, 0x44) != (0xFFFFFFFF, 3, 98219):
        raise na.NativeError("station-1 TL header/row1 unexpected")
    if (struct.unpack_from("<I", btl, 0x50)[0], struct.unpack_from("<I", btl, 0x54)[0]) != (98220, 98228):
        raise na.NativeError("station-1 TL rows 2/3 unexpected")
    if struct.unpack_from("<I", btl, 0x5C)[0] != ST1_STATION or struct.unpack_from("<I", btl, 0x60)[0] != 24000:
        raise na.NativeError("station-1 TL +0x5C/+0x60 unexpected")

    st_rel_offsets = sorted(r - (8 + st.off) for r in m.ext_rel if 8 + st.off <= r < 8 + st.off + st.size)
    exp_st_rel = sorted([0x14, 0x18, 0x1C, 0x20, 0x24, 0x28, 0x30]
                        + [0x40 + 12 * i for i in range(19)]
                        + [0x128 + 4 * j for j in range(20)]
                        + [0x17C])
    if st_rel_offsets != exp_st_rel:
        raise na.NativeError(f"station-1 reloc offsets changed: {len(st_rel_offsets)}")
    tl_rel_offsets = sorted(r - (8 + tl.off) for r in m.ext_rel if 8 + tl.off <= r < 8 + tl.off + tl.size)
    exp_tl_rel = sorted([0x8, 0x4C, 0x50, 0x54, 0x68, 0x6C, 0x84, 0x94, 0xA4, 0xA8, 0xAC, 0xB0])
    if tl_rel_offsets != exp_tl_rel:
        raise na.NativeError(f"station-1 TL reloc offsets changed: {tl_rel_offsets}")

    c14_refs = [struct.unpack_from("<I", m.data, c14.off + 8 + 4 * i)[0] for i in range(CLASS14_COUNT_BEFORE)]
    if c14_refs[141] != ST1_ST_ROW or MOB_ST_EXT_ROW in c14_refs:
        raise na.NativeError("class-14 station-1 ref missing or Mobland already registered")
    relset = set(m.ext_rel)
    for i in range(CLASS14_COUNT_BEFORE):
        if (8 + c14.off + 8 + 4 * i) not in relset:
            raise na.NativeError(f"class-14 ref {i} has no ext_rel entry")

    ext_expected = dict(b46_ext_checks())
    for row, want in ext_expected.items():
        if m.ext[row] != want:
            raise na.NativeError(f"ext[{row}] is {m.ext[row]}, expected {want}")

    # templates reproduce known objects byte-for-byte
    if m.obj_bytes(m.objects[m.by_hash[b46.BUDU_TAG]]) != b46.build_tag_bytes():
        raise na.NativeError("budu tag template mismatch")
    if m.obj_bytes(m.objects[m.by_hash[b46.BUDU_TRACK]]) != b46.build_track_bytes(b46.BUDU_TRACK, 98214, 98215):
        raise na.NativeError("budu track template mismatch")

    new_hashes = [MOB_STATION, MOB_TL]
    for t in MOB_TRACKS:
        new_hashes += [t["tag_hash"], t["title_hash"], t["track_hash"], t["rtt_hash"], t["rtb_hash"]]
    if len(new_hashes) != 17 or len(set(new_hashes)) != 17:
        raise na.NativeError(f"expected 17 unique new music hashes, got {len(set(new_hashes))}")
    ext_hashes_old = {h for h, _ in m.ext}
    for h in new_hashes:
        if h in m.by_hash or h in ext_hashes_old:
            raise na.NativeError(f"new music hash 0x{h:08x} already exists in music objects/ext")

    plan_ext = ext_rows_plan()
    for i in range(3):
        if plan_ext[i] != (MOB_TRACKS[i]["sound_hash"], 2):
            raise na.NativeError("sound ext row order mismatch")
        if plan_ext[3 + i] != (MOB_TRACKS[i]["title_hash"], 4):
            raise na.NativeError("title ext row order mismatch")
        if plan_ext[6 + i] != (MOB_TRACKS[i]["tag_hash"], 4):
            raise na.NativeError("tag ext row order mismatch")
        if plan_ext[9 + i] != (MOB_TRACKS[i]["track_hash"], 4):
            raise na.NativeError("track ext row order mismatch")
    if plan_ext[12] != (MOB_TL, 4) or plan_ext[13] != (MOB_STATION, 4):
        raise na.NativeError("TL/station ext row mismatch")
    if any(row in m.ext for row in plan_ext):
        raise na.NativeError("one of the 14 new (hash, kind) ext rows already exists")

    # --- step 1: class-14 insert (+4 B) ----------------------------------------
    insert_at = c14.off + CLASS14_SIZE_BEFORE
    if insert_at not in {off for _, off in m.index}:
        raise na.NativeError("class-14 is not followed by an indexed object; cannot extend safely")
    shift_at = 8 + insert_at
    if shift_at in relset:
        raise na.NativeError("shift_at already present in ext_rel")

    data = bytearray(m.data)
    data[c14.off + 5] = CLASS14_COUNT_AFTER
    data[insert_at:insert_at] = na.p32(MOB_ST_EXT_ROW)
    if len(data) != SRC_MUSIC_DATA_LEN + 4:
        raise na.NativeError("post-insert data length mismatch")

    index_work = [(h, off + 4 if off >= insert_at else off) for h, off in m.index]
    rel_work = [f + 4 if f >= shift_at else f for f in m.ext_rel] + [shift_at]

    # --- step 2: append 17 new objects at FINAL offsets ------------------------
    new_objs: list[tuple[str, int, bytes, list[int]]] = []  # (name, hash, bytes, rel_offsets_in_obj)
    for i, t in enumerate(MOB_TRACKS):
        new_objs.append((f"tag_{i}", t["tag_hash"], build_tag_bytes_for(t["tag_text"].encode("ascii")), []))
        new_objs.append((f"title_{i}", t["title_hash"],
                         b46.build_title_bytes(t["title_hash"], t["title_text"].encode("ascii"), EXT_TAG_ROWS[i]),
                         [0x64]))
        new_objs.append((f"track_{i}", t["track_hash"],
                         b46.build_track_bytes(t["track_hash"], EXT_SOUND_ROWS[i], EXT_TITLE_ROWS[i]),
                         [0x0C, 0x10]))
        new_objs.append((f"rtt_{i}", t["rtt_hash"], b46.build_rtt_bytes(t["trackid"]), []))
        new_objs.append((f"rtb_{i}", t["rtb_hash"], b46.build_rtb_bytes(mob_cue_grid(t)), []))

    # Mobland TL clone
    b_mob_tl = bytearray(btl)
    struct.pack_into("<III", b_mob_tl, 0x4C, *EXT_TRACK_ROWS)
    struct.pack_into("<I", b_mob_tl, 0x5C, MOB_STATION)
    struct.pack_into("<I", b_mob_tl, 0x60, MOB_WHEEL_POS)
    struct.pack_into("<I", b_mob_tl, 0x94, MOB_TL_EXT_ROW)
    new_objs.append(("mob_tl", MOB_TL, bytes(b_mob_tl), tl_rel_offsets))

    # Mobland class-16 clone
    b_mob_st = bytearray(bst)
    struct.pack_into("<I", b_mob_st, 0x08, MOB_STATION)
    struct.pack_into("<I", b_mob_st, 0x0C, MOB_WHEEL_POS)
    for s in range(19):
        struct.pack_into("<I", b_mob_st, 0x40 + 12 * s, MOB_TL_EXT_ROW)
    new_objs.append(("mob_st", MOB_STATION, bytes(b_mob_st), st_rel_offsets))

    if len(new_objs) != 17:
        raise na.NativeError("new object list length != 17")
    new_index_add: list[tuple[int, int]] = []
    obj_offs: dict[str, int] = {}
    obj_rel_file: list[int] = []
    for name, h, b, rels_in_obj in new_objs:
        if len(b) % 4 or len(data) % 4:
            raise na.NativeError(f"new object {name} not 4-byte aligned")
        off = len(data)
        data.extend(b)
        obj_offs[name] = off
        new_index_add.append((h, off))
        for r in rels_in_obj:
            if r >= len(b):
                raise na.NativeError(f"reloc offset {r} outside object {name}")
            obj_rel_file.append(8 + off + r)

    if len(data) != NEW_MUSIC_DATA_LEN:
        raise na.NativeError(f"final music data length {len(data):#x} != {NEW_MUSIC_DATA_LEN:#x}")
    if len(obj_rel_file) != 68 or len(set(obj_rel_file)) != 68:
        raise na.NativeError("expected 68 unique object relocation offsets")

    old_rel_after_shift = set(rel_work) - {shift_at}
    for r in obj_rel_file:
        if r in old_rel_after_shift or r == shift_at:
            raise na.NativeError(f"new object relocation {r:#x} collides with existing relocation")

    new_ext = list(m.ext) + plan_ext
    new_rel = sorted(rel_work + obj_rel_file)
    sort_key = m.index_sort_key()
    new_index = sorted(index_work + new_index_add, key=lambda t: sort_key(t[0]))

    if (len(new_ext), len(new_rel), len(new_index)) != (NEW_MUSIC_EXT_COUNT, NEW_MUSIC_EXT_REL_COUNT,
                                                      NEW_MUSIC_OBJECTS):
        raise na.NativeError("music tail counts mismatch before serialization")

    out = (
        struct.pack("<II", na.SCHEMA_MUSIC, len(data)) + bytes(data)
        + b"".join(m.tables)
        + na.p32(len(new_index))
        + b"".join(struct.pack("<II", h, off) for h, off in new_index)
        + b"".join(m.sections)
        + na.p32(len(new_ext))
        + b"".join(struct.pack("<II", h, k) for h, k in new_ext)
        + na.p32(len(new_rel))
        + b"".join(na.p32(r) for r in new_rel)
    )
    if len(out) - len(raw) != MUSIC_FILE_DELTA:
        raise na.NativeError(f"music file delta {len(out) - len(raw)} != {MUSIC_FILE_DELTA}")

    # --- fail-closed read-back -------------------------------------------------
    after = na.Meta(out, "v0.47.0-music")
    if (after.schema, len(after.data), len(after.objects), len(after.ext), len(after.ext_rel)) != (
            86, NEW_MUSIC_DATA_LEN, NEW_MUSIC_OBJECTS, NEW_MUSIC_EXT_COUNT, NEW_MUSIC_EXT_REL_COUNT):
        raise na.NativeError("music header/counts read-back failed")
    if after.tables != m.tables or after.sections != m.sections:
        raise na.NativeError("music tables/sections changed")
    if after.ext != new_ext or after.ext_rel != new_rel:
        raise na.NativeError("music ext/ext_rel read-back mismatch")

    after_by_hash = {o.hash: o for o in after.objects}
    for o0 in m.objects:
        o1 = after_by_hash.get(o0.hash)
        if o1 is None:
            raise na.NativeError(f"existing object lost: 0x{o0.hash:08x}")
        exp_off = o0.off + (4 if o0.off >= insert_at else 0)
        exp_size = CLASS14_SIZE_AFTER if o0.hash == CLASS14_HASH else o0.size
        if (o1.off, o1.size, o1.cls) != (exp_off, exp_size, o0.cls):
            raise na.NativeError(f"existing object header wrong after shift: 0x{o0.hash:08x} "
                                 f"got {(o1.off, o1.size, o1.cls)} expected {(exp_off, exp_size, o0.cls)}")
        b0, b1 = m.obj_bytes(o0), after.obj_bytes(o1)
        if o0.hash == CLASS14_HASH:
            rel_in = CLASS14_SIZE_BEFORE  # 576 == 8 + 142*4
            if not (b1[:5] == b0[:5] and b1[5] == CLASS14_COUNT_AFTER
                    and b1[6:rel_in] == b0[6:rel_in] and b1[rel_in:rel_in + 4] == na.p32(MOB_ST_EXT_ROW)
                    and len(b1) == CLASS14_SIZE_AFTER):
                raise na.NativeError("class-14 bytes outside count/entry-142 changed")
        else:
            if b0 != b1:
                raise na.NativeError(f"existing object bytes changed (must be identical): 0x{o0.hash:08x}")

    for name, h, b, _ in new_objs:
        o1 = after.objects[after.by_hash[h]]
        if after.obj_bytes(o1) != b or o1.off != obj_offs[name]:
            raise na.NativeError(f"new object {name} read-back mismatch")
        if (h, obj_offs[name]) not in after.index:
            raise na.NativeError(f"new index entry missing for {name}")

    # semantic graph read-back
    rel_after = set(after.ext_rel)
    btl_m = after.obj_bytes(after.objects[after.by_hash[MOB_TL]])
    mob_tl_rows = [struct.unpack_from("<I", btl_m, 0x4C + 4 * i)[0] for i in range(3)]
    if mob_tl_rows != EXT_TRACK_ROWS or after.ext[MOB_TL_EXT_ROW] != (MOB_TL, 4):
        raise na.NativeError("Mobland TL rows read-back mismatch")
    if (struct.unpack_from("<I", btl_m, 0x5C)[0] != MOB_STATION
            or struct.unpack_from("<I", btl_m, 0x60)[0] != MOB_WHEEL_POS
            or struct.unpack_from("<I", btl_m, 0x94)[0] != MOB_TL_EXT_ROW
            or (8 + obj_offs["mob_tl"] + 0x94) not in rel_after):
        raise na.NativeError("Mobland TL self/station fields read-back mismatch")
    tl_track_hashes = [after.ext[r][0] for r in mob_tl_rows]
    if tl_track_hashes != [t["track_hash"] for t in MOB_TRACKS]:
        raise na.NativeError(f"Mobland TL resolved track hashes wrong: {tl_track_hashes}")

    bst_m = after.obj_bytes(after.objects[after.by_hash[MOB_STATION]])
    for s in range(19):
        if struct.unpack_from("<I", bst_m, 0x40 + 12 * s)[0] != MOB_TL_EXT_ROW:
            raise na.NativeError(f"Mobland slot {s} not pointing to Mobland TL ext row")
        if (8 + obj_offs["mob_st"] + 0x40 + 12 * s) not in rel_after:
            raise na.NativeError(f"Mobland slot {s} relocation missing")

    for i, t in enumerate(MOB_TRACKS):
        trk_b = after.obj_bytes(after.objects[after.by_hash[t["track_hash"]]])
        srow, trow = struct.unpack_from("<II", trk_b, 0x0C)
        if after.ext[srow] != (t["sound_hash"], 2) or after.ext[trow] != (t["title_hash"], 4):
            raise na.NativeError(f"{t['key']}: track ext resolution mismatch")
        tit_b = after.obj_bytes(after.objects[after.by_hash[t["title_hash"]]])
        tag_row = struct.unpack_from("<I", tit_b, 0x64)[0]
        if after.ext[tag_row] != (t["tag_hash"], 4):
            raise na.NativeError(f"{t['key']}: title->tag resolution mismatch")
        tag_b = after.obj_bytes(after.objects[after.by_hash[t["tag_hash"]]])
        if tag_b[5:5 + len(t["tag_text"])].decode("ascii") != t["tag_text"]:
            raise na.NativeError(f"{t['key']}: tag text mismatch")

    info = dict(
        sha256_before=sha(raw), sha256_after=sha(out),
        size_before=len(raw), size_after=len(out), size_delta=len(out) - len(raw),
        data_len_before=SRC_MUSIC_DATA_LEN, data_len_after=len(after.data), data_delta=MUSIC_DATA_DELTA,
        objects_before=SRC_MUSIC_OBJECTS, objects_after=len(after.objects),
        ext_count_before=SRC_MUSIC_EXT_COUNT, ext_count_after=len(after.ext),
        ext_rel_before=SRC_MUSIC_EXT_REL_COUNT, ext_rel_after=len(after.ext_rel),
        class14=dict(before_count=142, after_count=143, before_size=576, after_size=580,
                     insert_at=insert_at, shift_at=shift_at, entry141_row=ST1_ST_ROW,
                     entry142_row=MOB_ST_EXT_ROW),
        mob_tl=dict(hash=f"0x{MOB_TL:08x}", off=obj_offs["mob_tl"], ext_row=MOB_TL_EXT_ROW,
                    rows=mob_tl_rows, track_hashes=[f"0x{h:08x}" for h in tl_track_hashes],
                    station_hash=f"0x{MOB_STATION:08x}", wheel_pos=MOB_WHEEL_POS),
        mob_station=dict(hash=f"0x{MOB_STATION:08x}", off=obj_offs["mob_st"], ext_row=MOB_ST_EXT_ROW,
                         wheel_pos=MOB_WHEEL_POS, slots=19, pairs=10, flags_byte=3, tag_depth=6),
        mob_tracks=[dict(key=t["key"], track=f"0x{t['track_hash']:08x}", title=f"0x{t['title_hash']:08x}",
                         tag=f"0x{t['tag_hash']:08x}", sound=f"0x{t['sound_hash']:08x}",
                         trackid=t["trackid"], tag_text=t["tag_text"],
                         cue=[[ms, fl] for ms, fl in t["cue"]]) for t in MOB_TRACKS],
        station1_and_tl_byte_identical=True,
        all_old_objects_byte_identical=True,
        tables_sections_unchanged=True,
    )
    return out, info


def b46_ext_checks() -> dict[int, tuple[int, int]]:
    return {
        98212: (b46.BUDU_TAG, 4), 98213: (b46.RAY_TAG, 4),
        98214: (b46.BUDU_SOUND, 2), 98215: (b46.BUDU_TITLE, 4),
        98216: (b46.RAY_SOUND, 2), 98217: (b46.RAY_TITLE, 4),
        98218: (MUSIC_CAT, 4), 98219: (b46.BUDU_TRACK, 4), 98220: (b46.RAY_TRACK, 4),
        98221: (ST1_TL, 4), 98222: (ST1_STATION, 4),
        98223: (0x08316417, 4), 98224: (0xEB1CEDD0, 4),
        98225: (b46.BEAMER_SOUND, 2), 98226: (b46.BEAMER_TITLE, 4),
        98227: (b46.BEAMER_TAG, 4), 98228: (b46.BEAMER_TRACK, 4),
    }


def patch_sounds(raw: bytes) -> tuple[bytes, dict]:
    verify_static_constants()
    m = na.Meta(raw, "v0.46.0-sounds")
    if m.schema != na.SCHEMA_SOUNDS:
        raise na.NativeError(f"expected schema 166 sounds_common, got {m.schema}")
    if len(m.data) != SRC_SOUNDS_DATA_LEN or len(m.objects) != SRC_SOUNDS_OBJECTS:
        raise na.NativeError(f"unexpected sounds shape: data={len(m.data):#x} obj={len(m.objects)}")

    _, srows = na.sound_ref_table(m)
    if len(srows) != SRC_SREF_COUNT:
        raise na.NativeError(f"unexpected sref count {len(srows)}")
    _, n_rel, rel = b44.ext_rel_span(m)
    if n_rel != SRC_SOUNDS_EXT_REL_COUNT:
        raise na.NativeError(f"unexpected ext_rel count {n_rel}")
    if srows[SHARED_DEF_ROWS[0]] != (0xB301223E, 2) or srows[SHARED_DEF_ROWS[1]] != (0x20E07DFF, 2):
        raise na.NativeError("shared radio definition sref rows changed")
    if srows[198193] != (0x3A80D69F, 2) or srows[198194] != (0x70AF47E1, 2) or srows[198195] != (0x42B453EF, 2):
        raise na.NativeError("budu/rayskiye/beamer class-8 sref rows changed")

    # template byte-for-byte verification on beamer pair (proven live in run 60)
    c8_bea = m.obj_bytes(m.objects[m.by_hash[b46.BEAMER_SOUND]])
    lf_bea = m.obj_bytes(m.objects[m.by_hash[b46.BEAMER_LEAF]])
    exp_c8_bea = na.SOUND_CLASS8_HEADER + na.p32(180094) + b"\x0c\x01" + na.p32(198195)
    exp_lf_bea = (b"\x0c\x00" + na.p32(b46.BEAMER_CONTAINER) + na.p32(b46.BEAMER_WAVE) + b"\x00\x00\x02"
                  + na.p32(SHARED_DEF_ROWS[0]) + na.p32(SHARED_DEF_ROWS[1]))
    if c8_bea != exp_c8_bea or lf_bea != exp_lf_bea:
        raise na.NativeError("beamer class-8/leaf bytes differ from template")

    sref_hashes = {x[0] for x in srows}
    cont_keys = [mob_container(t["stream"]) for t in MOB_TRACKS]
    wave_keys = [mob_wave(t["stream"]) for t in MOB_TRACKS]
    for k, t in enumerate(MOB_TRACKS):
        if t["sound_hash"] in m.by_hash or t["leaf_hash"] in m.by_hash:
            raise na.NativeError(f"{t['key']}: sound/leaf hash already in sounds objects")
        if t["sound_hash"] in sref_hashes or t["leaf_hash"] in sref_hashes:
            raise na.NativeError(f"{t['key']}: sound/leaf hash already in sref")
        if struct.pack("<I", cont_keys[k]) in raw:
            raise na.NativeError(f"{t['key']}: container key already present in sounds_common")

    # build 3 pairs
    data = bytearray(m.data)
    pairs = []
    for k, t in enumerate(MOB_TRACKS):
        s_off = len(data)
        c8 = na.SOUND_CLASS8_HEADER + na.p32(t["dur_ms"]) + b"\x0c\x01" + na.p32(MOB_SREF_ROWS[k])
        data.extend(c8)
        l_off = len(data)
        lf = (b"\x0c\x00" + na.p32(cont_keys[k]) + na.p32(wave_keys[k]) + b"\x00\x00\x02"
              + na.p32(SHARED_DEF_ROWS[0]) + na.p32(SHARED_DEF_ROWS[1]))
        data.extend(lf)
        pairs.append((s_off, l_off, c8, lf))
        if s_off != SRC_SOUNDS_DATA_LEN + 46 * k or l_off != s_off + 25:
            raise na.NativeError(f"{t['key']}: pair offsets unexpected")
    if len(data) != NEW_SOUNDS_DATA_LEN:
        raise na.NativeError(f"new sounds data_len {len(data):#x} != {NEW_SOUNDS_DATA_LEN:#x}")

    # tail: section 1, section 2 (verbatim), sref, ext_rel
    tail = m.tail
    n0 = na.u32(tail, 0)
    s1_cnt_at = 4 + 4 * n0
    c1 = na.u32(tail, s1_cnt_at)
    s1_entries = list(struct.unpack_from(f"<{c1}I", tail, s1_cnt_at + 4)) if c1 < 2_000_000 else []
    s1_end = s1_cnt_at + 4 + 4 * c1
    if c1 != SRC_SEC1_COUNT or s1_entries[-1] != SEC1_LAST_BEFORE:
        raise na.NativeError(f"section 1 state unexpected: count={c1} last={s1_entries[-1] if s1_entries else None}")
    if s1_entries != sorted(set(s1_entries)):
        raise na.NativeError("section 1 not strictly sorted")
    n2 = na.u32(tail, s1_end)
    s2_end = s1_end + 4 + 4 * n2
    ref_at, _ = na.sound_ref_table(m)
    if ref_at != s2_end:
        raise na.NativeError(f"section 2 does not end at sref (s2_end={s2_end}, ref={ref_at})")
    after_rows = ref_at + 4 + 8 * len(srows)
    if na.u32(tail, after_rows) != n_rel or after_rows + 4 + 4 * n_rel != len(tail):
        raise na.NativeError("ext_rel tail shape unexpected")
    if rel != sorted(rel) or rel != sorted(set(rel)):
        raise na.NativeError("source sounds ext_rel not strictly sorted")

    cont_relocs = [8 + l_off + 2 for _, l_off, _, _ in pairs]
    for off in cont_relocs:
        if off <= s1_entries[-1] or off in set(s1_entries):
            raise na.NativeError(f"section 1 new offset {off:#x} not above last or already present")
    new_s1 = s1_entries + cont_relocs
    if new_s1 != sorted(set(new_s1)):
        raise na.NativeError("new section 1 not strictly sorted")

    new_rows = srows + [(t["leaf_hash"], 2) for t in MOB_TRACKS]
    rel_add = []
    for s_off, l_off, _, _ in pairs:
        rel_add.extend([8 + s_off + 21, 8 + l_off + 13, 8 + l_off + 17])
    rel_add = sorted(rel_add)
    if len(rel_add) != 9 or len(set(rel_add)) != 9 or rel_add[0] <= rel[-1]:
        raise na.NativeError(f"sounds ext_rel additions invalid: {[hex(x) for x in rel_add]}")
    new_rel = rel + rel_add

    new_tail = (
        tail[:s1_cnt_at]
        + na.p32(c1 + 3)
        + struct.pack(f"<{len(new_s1)}I", *new_s1)
        + tail[s1_end:ref_at]
        + na.p32(len(new_rows))
        + b"".join(struct.pack("<II", h, k) for h, k in new_rows)
        + na.p32(len(new_rel))
        + struct.pack(f"<{len(new_rel)}I", *new_rel)
    )

    # table 1: append 3 names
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
    if len(strings) != T1_STRINGS_OLD:
        raise na.NativeError(f"table1 strings len {len(strings)} != {T1_STRINGS_OLD}")
    if strings[offs[4992]:].split(b"\x00", 1)[0] != b"Core.RadioStation.flash_fm\\beamer_boy":
        raise na.NativeError("table1 name 4992 unexpected")

    new_strings = bytearray(strings)
    new_offs = list(offs)
    for t in MOB_TRACKS:
        raw_name = mob_t1_name(t["stream"]) + b"\x00"
        pad = (-len(raw_name)) % 4
        block = raw_name + b"\x00" * pad
        new_offs.append(len(new_strings))
        new_strings.extend(block)
    new_dec = struct.pack(f"<{T1_COUNT_NEW}I", *new_offs) + bytes(new_strings)
    if len(new_dec) % 4:
        raise na.NativeError(f"new decoded table1 size {len(new_dec)} not 4-aligned")
    new_enc = b43._encode_t1(new_dec)
    if len(new_enc) != len(new_dec) or b43._decode_t1(new_enc) != new_dec:
        raise na.NativeError("table1 encode round-trip failed")
    new_len1 = 4 + len(new_enc)
    new_cnt1 = T1_COUNT_NEW

    sort_key = m.index_sort_key()
    new_index_add = []
    for k, (s_off, l_off, _, _) in enumerate(pairs):
        new_index_add.append((MOB_TRACKS[k]["sound_hash"], s_off))
        new_index_add.append((MOB_TRACKS[k]["leaf_hash"], l_off))
    new_index = sorted(m.index + new_index_add, key=lambda t: sort_key(t[0]))

    out = (
        struct.pack("<II", na.SCHEMA_SOUNDS, len(data)) + bytes(data)
        + m.tables[0]
        + struct.pack("<II", new_len1, new_cnt1) + new_enc
        + na.p32(len(new_index))
        + b"".join(struct.pack("<II", h, off) for h, off in new_index)
        + new_tail
    )

    # expected file delta: data +138, table1 block (+3 offset words + padded names), index +48, tail +72
    exp_delta = 138 + ((len(new_dec) - T1_PAYLOAD_OLD)) + 6 * 8 + (3 * 4 + 3 * 8 + 9 * 4)
    if len(out) - len(raw) != exp_delta:
        raise na.NativeError(f"sounds file delta {len(out) - len(raw)} != {exp_delta}")

    # fail-closed read-back
    after = na.Meta(out, "v0.47.0-sounds")
    if (after.schema, len(after.data), len(after.objects), len(after.index)) != (
            166, NEW_SOUNDS_DATA_LEN, NEW_SOUNDS_OBJECTS, NEW_SOUNDS_OBJECTS):
        raise na.NativeError("sounds header/object count read-back failed")
    if after.tables[0] != m.tables[0]:
        raise na.NativeError("sounds table0 changed")
    after_by_hash = {o.hash: o for o in after.objects}
    for o0 in m.objects:
        o1 = after_by_hash.get(o0.hash)
        if o1 is None or (o1.off, o1.size, o1.cls) != (o0.off, o0.size, o0.cls):
            raise na.NativeError(f"existing sounds object moved: 0x{o0.hash:08x}")
        if after.obj_bytes(o1) != m.obj_bytes(o0):
            raise na.NativeError(f"existing sounds object changed: 0x{o0.hash:08x}")
    for k, (s_off, l_off, c8, lf) in enumerate(pairs):
        t = MOB_TRACKS[k]
        if after.obj_bytes(after.objects[after.by_hash[t["sound_hash"]]]) != c8:
            raise na.NativeError(f"{t['key']} class-8 read-back mismatch")
        if after.obj_bytes(after.objects[after.by_hash[t["leaf_hash"]]]) != lf:
            raise na.NativeError(f"{t['key']} leaf read-back mismatch")

    ref_a, rows_a = na.sound_ref_table(after)
    if rows_a != new_rows or ref_a != ref_at + 12:
        raise na.NativeError(f"sref read-back mismatch (ref_a={ref_a}, expected {ref_at + 12})")
    _, n_rel_a, rel_a = b44.ext_rel_span(after)
    if n_rel_a != NEW_SOUNDS_EXT_REL_COUNT or rel_a != new_rel:
        raise na.NativeError("sounds ext_rel read-back mismatch")

    pa = 0
    n0a = na.u32(after.tail, pa)
    pa += 4 + 4 * n0a
    c1a = na.u32(after.tail, pa)
    entries_a = list(struct.unpack_from(f"<{c1a}I", after.tail, pa + 4))
    if c1a != NEW_SEC1_COUNT or entries_a != new_s1:
        raise na.NativeError("section 1 read-back mismatch")
    for k, off in enumerate(cont_relocs):
        if struct.unpack_from("<I", out, off)[0] != cont_keys[k]:
            raise na.NativeError(f"section 1 offset {off:#x} does not point to container key {cont_keys[k]:#x}")

    l1a, c1n = struct.unpack_from("<II", out, 8 + NEW_SOUNDS_DATA_LEN + 4 + len0)
    if (l1a, c1n) != (new_len1, new_cnt1):
        raise na.NativeError("table1 header read-back mismatch")
    enc_a = out[8 + NEW_SOUNDS_DATA_LEN + 4 + len0 + 8:after.index_at]
    dec_a = b43._decode_t1(enc_a)
    if dec_a != new_dec:
        raise na.NativeError("table1 decode read-back mismatch")
    offs_a = list(struct.unpack_from(f"<{new_cnt1}I", dec_a, 0))
    strings_a = dec_a[new_cnt1 * 4:]
    if offs_a != new_offs:
        raise na.NativeError("table1 offsets read-back mismatch")
    t1_new_names = []
    for k in range(3):
        idx = T1_COUNT_OLD + k
        nm = strings_a[offs_a[idx]:].split(b"\x00", 1)[0].decode("ascii")
        if nm != ("Core.RadioStation.flash_fm\\" + MOB_TRACKS[k]["stream"]):
            raise na.NativeError(f"table1 name {idx} mismatch: {nm}")
        t1_new_names.append(nm)
    for i in range(T1_COUNT_OLD):
        a0 = offs[i]
        b0 = offs[i + 1] if i + 1 < T1_COUNT_OLD else len(strings)
        if strings_a[offs_a[i]:offs_a[i + 1]] != strings[a0:b0]:
            raise na.NativeError(f"table1 old name {i} changed")

    ids_before = na.intern_ids(na.reloc_keys(raw))
    ids_after = na.intern_ids(na.reloc_keys(out))
    if (set(ids_before) - set(ids_after)) or any(ids_after[k] != v for k, v in ids_before.items()):
        raise na.NativeError("existing bank ids changed")
    if len(ids_after) != 4996 or len(ids_before) != 4993:
        raise na.NativeError(f"distinct bank ids unexpected: {len(ids_before)} -> {len(ids_after)}")
    for k in range(3):
        want_id = MOB_TRACKS[k]["bank_id"]
        if ids_after[cont_keys[k]] != want_id or (T1_COUNT_OLD + k) != want_id:
            raise na.NativeError(f"Mobland bank id {ids_after.get(cont_keys[k])} != {want_id}")

    info = dict(
        sha256_before=sha(raw), sha256_after=sha(out),
        size_before=len(raw), size_after=len(out), size_delta=len(out) - len(raw),
        data_len_before=SRC_SOUNDS_DATA_LEN, data_len_after=NEW_SOUNDS_DATA_LEN,
        sref_count_before=SRC_SREF_COUNT, sref_count_after=len(rows_a),
        ext_rel_count_before=n_rel, ext_rel_count_after=n_rel_a,
        mob_offsets=[dict(sound_off=f"0x{s_off:x}", leaf_off=f"0x{l_off:x}",
                          class8_hash=f"0x{MOB_TRACKS[k]['sound_hash']:08x}",
                          leaf_hash=f"0x{MOB_TRACKS[k]['leaf_hash']:08x}",
                          sref_row=MOB_SREF_ROWS[k], duration_ms=MOB_TRACKS[k]["dur_ms"],
                          container_key=f"0x{cont_keys[k]:08x}", wave_key=f"0x{wave_keys[k]:08x}")
                     for k, (s_off, l_off, _, _) in enumerate(pairs)],
        mob_ext_rel_offsets=[f"0x{x:x}" for x in rel_add],
        sec1_count_before=c1, sec1_count_after=c1a,
        sec1_added_hex=[f"0x{x:x}" for x in cont_relocs], sec1_new_last_hex=f"0x{entries_a[-1]:x}",
        distinct_bank_ids_before=len(ids_before), distinct_bank_ids_after=len(ids_after),
        mob_bank_ids=[ids_after[c] for c in cont_keys],
        existing_bank_ids_unchanged=True,
        table1_count_before=T1_COUNT_OLD, table1_count_after=new_cnt1,
        table1_new_names=t1_new_names,
        table1_len1_before=len1, table1_len1_after=new_len1,
        table1_payload_before=T1_PAYLOAD_OLD, table1_payload_after=len(new_dec),
        table1_strings_before=T1_STRINGS_OLD, table1_strings_after=len(new_strings),
        table1_roundtrip=True, other_objects_unchanged=True,
    )
    return out, info


def patch_bank(raw: bytes) -> tuple[bytes, dict]:
    m = na.Meta(raw, "v0.46.0-bank")
    if m.schema != 26:
        raise na.NativeError(f"unexpected BankSizes schema {m.schema}")
    if BANK_OBJ not in m.by_hash:
        raise na.NativeError("BankSizes object 0xDB84788C absent")
    o = m.objects[m.by_hash[BANK_OBJ]]
    if o.cls != 27 or o.size != BANK_OBJ_SIZE_BEFORE:
        raise na.NativeError(f"BankSizes object shape {o.cls}/{o.size}")
    b = m.obj_bytes(o)
    if (struct.unpack_from("<I", b, 0)[0], struct.unpack_from("<I", b, 4)[0],
            struct.unpack_from("<I", b, 8)[0]) != (0x02FB3C1B, 0xAAAAAAAA, BANK_ROW_COUNT_BEFORE):
        raise na.NativeError("BankSizes header unexpected")
    rows = [struct.unpack_from("<6I", b, 12 + 24 * i) for i in range(BANK_ROW_COUNT_BEFORE)]
    if rows[5955] != b46.BANK_ROW_BUDU or rows[5956] != b46.BANK_ROW_RAY or rows[5957] != b46.BANK_ROW_BEAMER:
        raise na.NativeError(f"BankSizes rows 5955..5957 unexpected: {rows[5955:]}")

    new_rows_vals = []
    for t in MOB_TRACKS:
        key = mob_container(t["stream"])
        if any(r[0] == key for r in rows) or struct.pack("<I", key) in raw:
            raise na.NativeError(f"{t['key']}: container key already present in BankSizes")
        new_rows_vals.append((key, t["awc_size"], t["awc_size"], 2048, 0x2DF83B87, 2))

    insert_at = o.off + o.size
    row_blob = b"".join(struct.pack("<6I", *r) for r in new_rows_vals)
    data = bytearray(m.data[:insert_at]) + row_blob + m.data[insert_at:]
    struct.pack_into("<I", data, o.off + 8, BANK_ROW_COUNT_AFTER)
    shifted_count = sum(1 for _, off in m.index if off >= insert_at)
    entries = [(h, off + 72 if off >= insert_at else off) for h, off in m.index]
    out = (
        struct.pack("<II", 26, len(data)) + bytes(data)
        + b"".join(m.tables)
        + na.p32(len(entries))
        + b"".join(struct.pack("<II", h, off) for h, off in entries)
        + m.tail
    )
    if len(out) - len(raw) != 72:
        raise na.NativeError(f"BankSizes delta {len(out) - len(raw)} != 72")

    after = na.Meta(out, "v0.47.0-bank")
    if (after.schema, len(after.data), after.tables, after.tail) != (
            26, len(m.data) + 72, m.tables, m.tail):
        raise na.NativeError("BankSizes header/tables/tail changed")
    if len(after.objects) != len(m.objects) or len(after.index) != len(m.index):
        raise na.NativeError("BankSizes object/index count changed")
    o1 = after.objects[after.by_hash[BANK_OBJ]]
    if (o1.cls, o1.size, o1.off) != (27, BANK_OBJ_SIZE_AFTER, o.off):
        raise na.NativeError("BankSizes object header read-back failed")
    b1 = after.obj_bytes(o1)
    if (struct.unpack_from("<I", b1, 8)[0] != BANK_ROW_COUNT_AFTER
            or b1[:8] != b[:8] or b1[12:12 + o.size - 12] != b[12:]
            or b1[12 + 24 * 5958:] != row_blob):
        raise na.NativeError("BankSizes rows read-back failed")
    after_by_hash = {x.hash: x for x in after.objects}
    for x0 in m.objects:
        x1 = after_by_hash[x0.hash]
        exp_off = x0.off + 72 if x0.off >= insert_at else x0.off
        if x1.off != exp_off or x1.cls != x0.cls:
            raise na.NativeError(f"BankSizes object moved wrongly: 0x{x0.hash:08x}")
        if x0.hash == BANK_OBJ:
            continue
        if x1.size != x0.size or after.obj_bytes(x1) != m.obj_bytes(x0):
            raise na.NativeError(f"BankSizes object bytes changed: 0x{x0.hash:08x}")
    if after.index != entries:
        raise na.NativeError("BankSizes index order/offset mismatch")
    after.index_sort_key()

    def find_row(buf: bytes, key: int) -> tuple[int, tuple[int, ...]]:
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
        if len(res) != 1:
            raise na.NativeError(f"BankSizes key 0x{key:08x} matched {len(res)} rows")
        return res[0]

    row_offsets = {}
    for t in MOB_TRACKS:
        pos, vals = find_row(out, mob_container(t["stream"]))
        if vals[1] != t["awc_size"] or vals[2] != t["awc_size"]:
            raise na.NativeError(f"{t['key']}: BankSizes row size mismatch")
        row_offsets[t["key"]] = pos

    info = dict(
        sha256_before=sha(raw), sha256_after=sha(out),
        size_before=len(raw), size_after=len(out), size_delta=72,
        obj_off=o.off, obj_size_before=o.size, obj_size_after=o1.size,
        insert_at=insert_at, rows_before=BANK_ROW_COUNT_BEFORE, rows_after=BANK_ROW_COUNT_AFTER,
        new_rows=[dict(key=f"0x{r[0]:08x}", size=r[1]) for r in new_rows_vals],
        new_row_file_offsets=row_offsets,
        objects_shifted_after_insert=shifted_count,
        tables_tail_unchanged=True, other_objects_unchanged=True,
    )
    return out, info


def check_mob_awc(raw: bytes, t: dict) -> dict:
    if len(raw) != t["awc_size"] or sha(raw) != t["awc_sha"]:
        raise na.NativeError(f"{t['stream']}.awc asset mismatch: {len(raw)} B, {sha(raw)}")
    if (mob_wave(t["stream"]) & 0x1FFFFFFF) != t["cid"] or mob_container(t["stream"]) != cont_keys_check(t):
        raise na.NativeError(f"{t['key']}: wave/container hash mismatch")
    back = ma.parse_back(raw)
    if (back["cid"], back["ns"], back["blocks"], back["channels"], back["codec"]) != (
            t["cid"], t["ns"], t["blocks"], 2, 11):
        raise na.NativeError(f"{t['stream']}.awc header unexpected: {back['cid']:#x}/{back['ns']}/{back['blocks']}")
    if len(back["markers"]) != t["markers"]:
        raise na.NativeError(f"{t['stream']}.awc markers {len(back['markers'])} != {t['markers']}")
    mk = [m for m in back["markers"] if m[0] == ma.MK_TRACKID]
    if len(mk) != 1:
        raise na.NativeError(f"{t['stream']}.awc MK_TRACKID marker count != 1")
    tid = struct.unpack("<f", struct.pack("<I", mk[0][1]))[0]
    if tid != float(t["trackid"]):
        raise na.NativeError(f"{t['stream']}.awc MK_TRACKID {tid} != {t['trackid']}")
    beat = [(m[2] // 48, struct.unpack("<f", struct.pack("<I", m[1]))[0]) for m in back["markers"]
            if m[0] == ma.MK_BEAT]
    beat = [(ms, int(round(flag))) for ms, flag in beat]
    if beat != t["cue"] or mob_cue_grid(t) != t["cue"]:
        raise na.NativeError(f"{t['stream']}.awc beat markers {beat} != cue grid {t['cue']}")
    packets = b41.scan_packets(raw)
    if (packets["packets"], packets["min"], packets["max"], packets["unique"], packets["over_gate"],
            packets["pages_first_over_gate"], packets["blocks"], packets["ns"], packets["cid"]) != (
            t["packets"], 640, 640, 1, 0, 0, t["blocks"], t["ns"], t["cid"]):
        raise na.NativeError(f"{t['stream']}.awc packet gate failed: {packets}")
    streams = na.parse_awc(raw, t["stream"] + ".awc")
    if len(streams) != 1 or streams[0].sid != t["cid"] or streams[0].duration_ms != t["dur_ms"]:
        raise na.NativeError(f"{t['stream']}.awc parse_awc unexpected: {streams}")
    return dict(
        name=t["stream"], sha256=t["awc_sha"], size=t["awc_size"], cid=f"0x{back['cid']:08x}", ns=back["ns"],
        duration_ms=streams[0].duration_ms, packets=packets["packets"], packet_size=packets["max"],
        blocks=back["blocks"], markers=len(back["markers"]), mk_trackid=tid, beat_markers=beat,
    )


def cont_keys_check(t: dict) -> int:
    return mob_container(t["stream"])


def mob_label_plan() -> tuple[dict[str, str], dict[str, str]]:
    t_add: dict[str, str] = {}
    g_add: dict[str, str] = {}
    for t in MOB_TRACKS:
        t_add[t["s_key"]] = t["s_text"]
        t_add[t["a_key"]] = t["a_text"]
        g_add[t["s_key"]] = t["s_text"]
        g_add[t["a_key"]] = t["a_text"]
        g_add[f"0x{t['title_hash']:08X}"] = t["s_text"]
    g_add[MOB_LABEL_KEY] = MOB_LABEL_TEXT
    if len(t_add) != 6 or len(g_add) != 10:
        raise na.NativeError("Mobland label plan size mismatch")
    return t_add, g_add


def patch_labels(stage: Path, expect_global_before: dict[str, int] | None = None) -> dict:
    t_add, g_add = mob_label_plan()
    per_loc = {}
    g_lens_before = {}
    for loc in LOCALES:
        gpath = stage / trackid_rel(loc, "global.zldbmt.json")
        tpath = stage / trackid_rel(loc, "trackid.zldbmt.json")
        if not gpath.is_file() or not tpath.is_file():
            raise na.NativeError(f"{loc}: staged global/trackid label JSON missing")
        g = json.loads(gpath.read_text(encoding="utf-8"))
        t = json.loads(tpath.read_text(encoding="utf-8"))
        if not isinstance(g, dict) or not isinstance(t, dict):
            raise na.NativeError(f"{loc}: label JSON is not an object")
        if (len(t) != SRC_TRACKID_KEYS or STOCK_TRACKID_CHECK_KEY not in t
                or "Good 4 U" not in str(t[STOCK_TRACKID_CHECK_KEY])):
            raise na.NativeError(f"{loc}: staged trackid.zldbmt shape unexpected ({len(t)} keys)")
        g_lens_before[loc] = len(g)
        if expect_global_before is not None and len(g) != expect_global_before[loc]:
            raise na.NativeError(f"{loc}: global key count {len(g)} != expected {expect_global_before[loc]}")
        # previous labels (v0.45 + v0.46) must be present and consistent
        old_pairs = ("0x6AFEAE2D", "0xF0FBBA4D", "0x6EA6EDA0", "0xAEAAED9F", "0x3A9C04A7", "0x479B9EAA")
        for k in old_pairs:
            if k not in t or k not in g or t[k] != g[k] or not t[k]:
                raise na.NativeError(f"{loc}: previous label {k} missing or inconsistent")
        for gk in ("0x2EEBD017", "0x7D90A808", "0x3AB8B6E1", "0xB417AB3E", "0xEC536D31"):
            if gk not in g or not g[gk]:
                raise na.NativeError(f"{loc}: global label {gk} missing")
        if g["0xEC536D31"] != "POSHLAYA MOLLY":
            raise na.NativeError(f"{loc}: station-1 global name changed")
        if any(k in g for k in g_add) or any(k in t for k in t_add):
            raise na.NativeError(f"{loc}: Mobland label keys already present (refusing overwrite)")

        new_g = dict(sorted({**g, **g_add}.items()))
        new_t = dict(sorted({**t, **t_add}.items()))
        if len(new_g) != len(g) + 10 or any(new_g[k] != v for k, v in g.items()):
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
                            starburster=rb_t[MOB_TRACKS[0]["s_key"]],
                            station_name=rb_g[MOB_LABEL_KEY])
    return dict(
        locales=list(LOCALES), locale_count=len(LOCALES),
        added_global_keys=g_add, added_trackid_keys=t_add,
        trackid_keys=NEW_TRACKID_KEYS, trackid_keys_before=SRC_TRACKID_KEYS,
        global_keys_by_locale={loc: per_loc[loc]["global_keys"] for loc in LOCALES},
        global_keys_before_by_locale=g_lens_before,
        global_keys_delta=10,
        per_locale=per_loc,
    )


def check_mob_icon(raw: bytes) -> dict:
    if len(raw) != MOB_ICON_SIZE or sha(raw) != MOB_ICON_SHA:
        raise na.NativeError(f"Mobland icon asset mismatch: {len(raw)} B, {sha(raw)}")
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise na.NativeError("Mobland icon is not a PNG")
    w, h = struct.unpack(">II", raw[16:24])
    if (w, h, raw[25]) != (512, 512, 6):
        raise na.NativeError(f"Mobland icon IHDR unexpected: {w}x{h} color_type={raw[25]}")
    if name64("radio_mobland") != MOB_NAME64:
        raise na.NativeError("Mobland icon name64 hash mismatch")
    return dict(sha256=MOB_ICON_SHA, size=MOB_ICON_SIZE, width=w, height=h,
                ttpf_texture_hash=f"0x{MOB_NAME64:016x}", staging_rel=ICON_MOB_REL)


def build(src: Path, dst: Path, skip_zmt_pack: bool = False) -> dict:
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
    if len(manifest.get("files", [])) != 34:
        raise na.NativeError("source manifest files count != 34")
    before_tree = b41.tree(src)
    if len(before_tree) != 35 or sorted(manifest["files"]) != sorted(k for k in before_tree if k != MAN):
        raise na.NativeError("source manifest files list does not match source staging tree")

    raw_sounds = (src / SOUNDS).read_bytes()
    raw_music = (src / MUSIC).read_bytes()
    raw_bank = (src / BANK_SIZES).read_bytes()
    for label, raw, want_sha in (
        (SOUNDS, raw_sounds, SRC_SOUNDS_SHA),
        (MUSIC, raw_music, SRC_MUSIC_SHA),
        (BANK_SIZES, raw_bank, SRC_BANK_SHA),
        (AWC_BUDU, (src / AWC_BUDU).read_bytes(), SRC_BUDU_AWC_SHA),
        (AWC_RAY, (src / AWC_RAY).read_bytes(), SRC_RAY_AWC_SHA),
        (AWC_BEAMER, (src / AWC_BEAMER).read_bytes(), SRC_BEAMER_AWC_SHA),
        (ZMT_REL, (src / ZMT_REL).read_bytes(), SRC_ZMT_SHA),
        (ICON_ST1_REL, (src / ICON_ST1_REL).read_bytes(), SRC_ICON_ST1_SHA),
    ):
        if sha(raw) != want_sha:
            raise na.NativeError(f"source file {label} SHA256 does not match verified v0.46.0")
    for t in MOB_TRACKS:
        if (src / awc_rel(t["stream"])).exists():
            raise na.NativeError(f"Mobland AWC already in source staging: {t['stream']}")
    if (src / ICON_MOB_REL).exists():
        raise na.NativeError("Mobland icon already present in source staging")

    raw_mob_awcs = []
    awc_infos = []
    for t in MOB_TRACKS:
        raw_a = (MOD / "assets/audio" / (t["stream"] + ".awc")).read_bytes()
        raw_mob_awcs.append(raw_a)
        awc_infos.append(check_mob_awc(raw_a, t))
    icon_raw = MOB_ICON_ASSET.read_bytes()
    icon_info = check_mob_icon(icon_raw)
    if skip_zmt_pack:
        zmt_bytes = ZMT_ASSET.read_bytes()
        if len(zmt_bytes) != ZMT_V0470_SIZE or sha(zmt_bytes) != ZMT_V0470_SHA:
            raise na.NativeError("prebuilt ZMT asset hash mismatch")
        zmt_info = dict(skipped_pack=True, size=len(zmt_bytes), sha256=sha(zmt_bytes),
                        equals_repo_asset=True)
    else:
        zmt_bytes, zmt_info = build_zmt_bytes()

    new_music, m_info = patch_music_common(raw_music)
    new_sounds, s_info = patch_sounds(raw_sounds)
    new_bank, b_info = patch_bank(raw_bank)

    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp_outer = Path(tempfile.mkdtemp(prefix="t_b47_outer_", dir=dst.parent))
    try:
        stage = tmp_outer / "copy"
        shutil.copytree(src, stage)
        (stage / SOUNDS).write_bytes(new_sounds)
        (stage / MUSIC).write_bytes(new_music)
        (stage / BANK_SIZES).write_bytes(new_bank)
        for t, raw_a in zip(MOB_TRACKS, raw_mob_awcs):
            ap = stage / awc_rel(t["stream"])
            ap.parent.mkdir(parents=True, exist_ok=True)
            ap.write_bytes(raw_a)
        (stage / ZMT_REL).write_bytes(zmt_bytes)
        (stage / ICON_MOB_REL).parent.mkdir(parents=True, exist_ok=True)
        (stage / ICON_MOB_REL).write_bytes(icon_raw)
        l_info = patch_labels(stage, expect_global_before=SRC_GLOBAL_KEYS_BY_LOC)
        if l_info["global_keys_by_locale"] != NEW_GLOBAL_KEYS_BY_LOC:
            raise na.NativeError("per-locale global label key counts after merge mismatch")

        manifest["version"] = DST_VERSION
        manifest["description"] = (
            "Konchelga custom radio / session 117 / run 61: v0.46.0 (POSHLAYA MOLLY 0xEC536D31 and its "
            "tracklist 0x0F1BFFD1 byte-identical: budu 1003 -> rayskiye 1005 -> beamer_boy 1006, "
            "flags_byte=3) + NEW second station MOBLAND (radio_mobland 0x657C50D8, name64 "
            "0x9854bafe287adcc5, WheelPosition 25000, class-16 clone of station 1 with flags_byte=3, "
            "tag depth 6, music-only pairs (178,10485), own class-17 direct TL 0x45E3F4FD with 3 tracks: "
            "mobland_starburster 1008 (Fontaines D.C. - Starburster, 264824 ms, cue 7, Opus CBR 640 B), "
            "mobland_foggy_dew 1010 (The Young Dubliners - The Foggy Dew, 191913 ms, 7 cues), "
            "mobland_lust_for_life 1012 (Iggy Pop - Lust for Life The Prodigy Remix, 300141 ms, 7 cues)). "
            "MUSIC: class-14 count 142 -> 143 (+ref at index 142 -> ext 98242 Mobland station, +4 B insert "
            "at 0x11201C, all later index/ext_rel offsets shifted +4); 17 appended objects (3 tags "
            "0x3257A260/0xD8C0DBF3/0xB1E2A0F4 with distinct artist texts, 3 titles "
            "0xD6B3D465/0xB392D9E4/0x77699C8A, 3 tracks 0x034A3480/0x61C25322/0x727BC545, 3 RTTs "
            "0x31E8B647/0x8E9BBC0B/0xA1EF0D48 trackids 1008/1010/1012, 3 RTBs "
            "0xD7E1440A/0xA491877E/0xD3950662, Mobland TL, Mobland class-16); +14 ext rows 98229..98242, "
            "ext_rel 599107 -> 599176 (+69), data +1488 B (file +2012 B). SOUNDS: 3 class-8 "
            "0x1CC30012/0xEDF1E44E/0x62064363 + 3 leaves 0xE7003B03/0x188EF379/0xCFBFD04D at "
            "0x922EF9..0x922F83 (+138 B); sref 198196 -> 198199; section 1 count 51816 -> 51819 "
            "(+0x922F1C/0x922F4A/0x922F78 -> bank ids 4993/4994/4995, existing ids 0..4992 unchanged); "
            "ext_rel 363171 -> 363180 (+9); table1 count 4993 -> 4996 (+3 names). BANK SIZES: rows "
            "5958..5960 keys 0xBA0E6C42/0xFEA5F498/0x4A1B5BC6 sizes 9112064/6603248/10326544 (+72 B, "
            "count 5958 -> 5961). ZMT: 25 -> 26 items (stock 24 + station 1 + Mobland, 2432 B). ICON: "
            "radio_mobland.png added to ttdb_ui.ttpf. LABELS: 13 locales, trackid 1709 -> 1715 keys, "
            "global +10 keys (3 titles, 3 artists, 3 S/A global mirrors, 0x657C50D8='MOBLAND'). "
            "Stock stations and shared stock objects untouched."
        )
        manifest["files"] = sorted(k for k in b41.tree(stage) if k != MAN)
        (stage / MAN).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        after_tree = b41.tree(stage)
        common = set(before_tree) & set(after_tree)
        changed = sorted(k for k in common if before_tree[k] != after_tree[k])
        added = sorted(set(after_tree) - set(before_tree))
        removed = sorted(set(before_tree) - set(after_tree))
        exp_changed = sorted(
            [SOUNDS, MUSIC, BANK_SIZES, MAN, ZMT_REL]
            + [trackid_rel(loc, "global.zldbmt.json") for loc in LOCALES]
            + [trackid_rel(loc, "trackid.zldbmt.json") for loc in LOCALES]
        )
        exp_added = sorted([awc_rel(t["stream"]) for t in MOB_TRACKS] + [ICON_MOB_REL])
        if changed != exp_changed or added != exp_added or removed != []:
            raise na.NativeError(f"unexpected tree diff: changed={changed} added={added} removed={removed}")
        if (after_tree[SOUNDS] != sha(new_sounds) or after_tree[MUSIC] != sha(new_music)
                or after_tree[BANK_SIZES] != sha(new_bank) or after_tree[ZMT_REL] != sha(zmt_bytes)
                or after_tree[ICON_MOB_REL] != MOB_ICON_SHA):
            raise na.NativeError("staged payload sha mismatch after write")
        for t, info_a in zip(MOB_TRACKS, awc_infos):
            if after_tree[awc_rel(t["stream"])] != info_a["sha256"]:
                raise na.NativeError(f"staged AWC sha mismatch: {t['stream']}")
        if sorted(manifest["files"]) != sorted(k for k in after_tree if k != MAN) or len(manifest["files"]) != 38:
            raise na.NativeError("manifest files list mismatch with staged files")
        stage.rename(dst)
    except BaseException:
        b46._remove_tree_safely(tmp_outer, dst.parent, "t_b47_outer_")
        raise
    b46._remove_tree_safely(tmp_outer, dst.parent, "t_b47_outer_")

    return dict(
        status="STAGED_ONLY", src=str(src), dst=str(dst), version=DST_VERSION,
        changed=changed, added=added, removed=removed, files=len(after_tree),
        manifest_files_count=len(manifest["files"]),
        readback="PASS", tree_readback="PASS",
        source_sha256_verified=dict(
            sounds=SRC_SOUNDS_SHA, music=SRC_MUSIC_SHA, bank_sizes=SRC_BANK_SHA,
            budu_awc=SRC_BUDU_AWC_SHA, rayskiye_awc=SRC_RAY_AWC_SHA, beamer_awc=SRC_BEAMER_AWC_SHA,
            zmt=SRC_ZMT_SHA, icon_st1=SRC_ICON_ST1_SHA,
        ),
        station1_preserved_unchanged=True,
        mob_awcs=awc_infos, icon=icon_info, zmt=zmt_info,
        music=m_info, sounds=s_info, bank=b_info, labels=l_info,
        run61_observables=[
            "Station 1 (POSHLAYA MOLLY) is byte-identical to v0.46.0 -> tests tune-away-and-back with "
            "existing history: startup repeat on fresh boot vs clean sequential cycling after re-tune.",
            "Station 2 (MOBLAND 0x657C50D8) is a brand-new station hash with empty history at start and "
            "flags_byte=3 -> tests whether fresh-history station still duplicates track #1 (Starburster) "
            "at startup / first tune.",
            "UI radio wheel capacity: stock atArray was 25/25 full; Mobland is registered in class-14 "
            "(143 entries) with ZMT item 26 and icon 0x9854bafe287adcc5 -> checks whether 26th station "
            "appears on the wheel / can be tuned to, and whether icons/names show.",
            "Mobland 3 distinct tag objects (FONTAINES D.C. / THE YOUNG DUBLINERS / IGGY POP) -> pointer "
            "tag filter cannot reject any Mobland track; cyclic order expected Starburster -> The Foggy "
            "Dew -> Lust for Life (or startup duplicate before settling into cycle).",
            "Bank IDs: Mobland containers map to 4993 (0x1381), 4994 (0x1382), 4995 (0x1383) -> verify via "
            "probe leafwatch q1c0 low16 (0x1381/0x1382/0x1383) and d350 durations (264.824/191.913/300.141 s).",
        ],
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, required=True, help="source v0.46.0 staging directory (local-only)")
    ap.add_argument("--dst", type=Path, default=WORK / "build" / "staging-v0.47.0")
    ap.add_argument("--report", type=Path, default=WORK / "build" / "build-v0.47.0-report.json")
    ap.add_argument("--skip-zmt-pack", action="store_true",
                    help="use verified prebuilt assets/data/radiostationmetadata.zmt instead of calling vicerpf")
    a = ap.parse_args()
    info = build(a.src, a.dst, skip_zmt_pack=a.skip_zmt_pack)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(info, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(f"STAGED {info['dst']} v{info['version']}")
    print(f"  changed: {len(info['changed'])} files; added: {len(info['added'])} files; removed: {len(info['removed'])}")
    print(f"  manifest files: {info['manifest_files_count']}; trackid keys/locale: {info['labels']['trackid_keys']}")
    print(f"  music: class14 142 -> 143, +17 objects, data +{info['music']['data_delta']} B, "
          f"file {info['music']['size_delta']:+d} B, station1 byte-identical={info['music']['station1_and_tl_byte_identical']}")
    print(f"  sounds: sec1 {info['sounds']['sec1_count_before']} -> {info['sounds']['sec1_count_after']}, "
          f"Mobland bank ids {info['sounds']['mob_bank_ids']}, table1 {info['sounds']['table1_count_after']}")
    print(f"  bank: rows {info['bank']['rows_before']} -> {info['bank']['rows_after']}")
    print(f"report: {a.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
