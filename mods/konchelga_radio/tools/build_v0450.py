#!/usr/bin/env python3
"""Build v0.45.0 for run 59 (session 113): the three owner-requested data-only fixes on v0.44.0.

The owner explicitly asked to fix all three together ("Сейчас тебе нужно победить эти три
проблемы"): (1) track title not shown (D26), (2) rayskiye still silent (D72), (3) short DJ
transition stingers still present (D73). Stock stations and shared stock objects are NOT
touched; only our own objects plus complete stock-preserved language label tables change.

D72 — rayskiye leaf.bank container-id relocation (sounds_common section 1):
  v0.44.0 added rayskiye's 3 missing ext_rel file offsets (store-1 sref handle). In run 58
  store-1 handle resolved (probe p1c0 stayed 0x137e for budu, 0x137f = 0 lines) but rayskiye
  still died with 137 kill(reason=2) because a SECOND relocation array exists: tail section 1
  (leaf.bank u32 file offsets whose raw container keys get interned into dense runtime bank
  ids 0,1,2,...). Budu leaf 0x3A80D69F +2 is file offset 0x922E92 and IS section 1's last entry
  (interns container key 0x4309E344 to bank id 4990 = 0x137E). Rayskiye leaf 0x70AF47E1 +2 is
  file offset 0x922EC0 (holding container key 0x5AD782C9) and is MISSING from section 1, so
  leaf+2 is never rewritten to container id 4991 (0x137F).
  Fix: append u32 0x922EC0 to the end of section 1 (it is strictly greater than 0x922E92, so
  sorted order is preserved; count 51814 -> 51815, file +4 bytes). Everything else (data,
  pre-index tables, index, section 0, section 2, all 198195 sref rows, all 363168 ext_rel
  offsets) is byte-identical; simulated intern_ids changes ONLY by adding 0x5AD782C9 -> 4991
  and leave every existing id (stock 0..4989 and budu 4990) unchanged.

D73 — type=3 DJ stinger transitions (our own class-16 pair table):
  Our class-16 0xEC536D31 (408 B) has 10 category pairs at +0x128 all (178, 10361):
  r1=178 (music category 0x2BE42A81) -> r2=10361 (stock Flash FM class-23 0x27E7EF58 ->
  class-3 0x292FC1F6 pool of 6 class-22 DJ voice stingers, 3.3-6.4 s, recency ring 4).
  Stock Flash FM itself uses BOTH class-23 pair targets (9 pairs) AND a direct class-22 pair
  target (pair 4: r1=8870 category 0xF2E0DEB8 -> r2=9938 class-22 0xBDAC3B09, which ALSO uses
  silent sound 0xE38FCF16 via ext row 9862, only with a -2000/+2000 ms crossfade shift and an
  envelope handle). 0x12DEC30 handles r2's class 0x16 (22) branch directly (no class-23, no
  recency ring).
  Fix: in OUR class-16 ONLY, set +0x12C + 8*i (i=0..9) from ext row 10361 to ext row 10485
  (stock class-22 0xE8110925, kind 4). It references sound hash 0xE38FCF16 (Rockstar's silent
  dummy sound object, which 0xA7B340 / 0xA7B480 / 0xE0FA70 special-case to create NO voice and
  NO provider), has every handle slot = 0xFFFFFFFF (no envelope bound -> flags stay 1 -> no
  music ducking and immediate clean kill=7 at state 5) and +0x1C = 0 ms clock offset (no air
  clock shift). All 10 patched offsets are ALREADY in music_common.ext_rel, so size, index,
  tables, ext and ext_rel are byte-identical. Stock 0x27E7EF58 / 0x292FC1F6 and Flash FM are
  completely untouched.

D26 — track title/artist labels (RTT trackid -> joaat("<trackid>S"/"<trackid>A") -> trackid.zldbmt):
  class-32 stream_setup 0x11B0BD0 loads RTT class-19 by joaat("RTT_%08X") of the class-8 sound
  hash, stores {ms_pos, trackid} pairs at obj+0xC0, and 0x2462C30 looks up current trackid at
  position; 0x4C0BC70 / 0x4C0BDA0 format "<trackid>S" / "<trackid>A" label hashes looked up in
  trackid.zldbmt (stock key 0xDE689594 = joaat("7013S") = 'Good 4 U' lives there, not global).
  Run 58 used trackid 1003 for BOTH tracks and never added "1003S"/"1003A" to trackid.zldbmt.
  Fix:
    - Budu keeps trackid 1003 (RTT_852BF263 0xA0DB2C35 and budu AWC MK_TRACKID untouched).
    - Rayskiye gets trackid 1005 (free in all 13 stock locales): RTT_0x0A554F83 (0x0A554F83 =
      joaat("RTT_D1449318")) entry trackid at file offset 8 + o.off + 16 = 7 147 899 changed
      1003 -> 1005 (ms_pos stays 1), and rayskiye AWC MK_TRACKID (0xA6D93246) float changed
      1003.0 -> 1005.0 (4-byte field; size and BankSizes unchanged). AWC float is for consistency;
      RTT is authoritative (flag obj+0x3A1=1 suppresses 0xBD AWC MK_TRACKID fallback).
    - For all 13 locales, add 4 keys to a FULL copy of stock trackid.zldbmt.json (1703 stock
      keys preserved verbatim -> 1707 keys) AND to the staged global.zldbmt.json:
        0x6AFEAE2D = joaat("1003S") -> global[0x7D90A808] ('Буду твоим пёсиком')
        0xF0FBBA4D = joaat("1003A") -> 'POSHLAYA MOLLY' (global[0x2EEBD017])
        0x6EA6EDA0 = joaat("1005S") -> global[0x3AB8B6E1] ('Райские цветы')
        0xAEAAED9F = joaat("1005A") -> 'POSHLAYA MOLLY' (global[0x2EEBD017])
  Stock trackid.zldbmt labels are read from the game via vicerpf convert (read-only) into
  OS %TEMP% so the build is self-contained and does not depend on work/re caches.

Usage:
  python build_v0450.py [--src work/session112/staging-v0.44.0]
                        [--dst work/session113/staging-v0.45.0]
                        [--report evidence/run59/build-v0.45.0.json]
                        [--trackid-cache work/re/trackid_all]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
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
DEFAULT_GAME = REPO.parent / "jeff_alpha_project"
DEFAULT_VICERPF = WORK / "vicerpf-src" / "target" / "release" / "vicerpf.exe"
sys.path.insert(0, str(HERE))
import build_v0410 as b41  # noqa: E402
import build_v0440 as b44  # noqa: E402
import native_author as na  # noqa: E402
import radio78 as r78  # noqa: E402

SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
BANK_SIZES = "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"
RAY_AWC = "audio.rpf/sfx/core.radiostation.flash_fm.rpf/rayskiye_tsvety.awc"
BUDU_AWC = "audio.rpf/sfx/core.radiostation.flash_fm.rpf/budu_tvoim_pesikom.awc"
MAN = "vicerpf-mod.json"

SRC_VERSION = "0.44.0"
DST_VERSION = "0.45.0"
SRC_SOUNDS_SHA = "3da617a936c177c541e1d58243f116acfba2face12df5a9137b84fb59884ffc9"
SRC_MUSIC_SHA = "e35423b7db03b812a4c40e32b65cfcb40c1f9cf306d0cffe0cdba5d159186637"
SRC_RAY_AWC_SHA = "171827ab82634dcf624eee5f81a620f0e767a86a91c77794b1c97934edda3607"
SRC_BUDU_AWC_SHA = "9eec87db86da98fce642180161b62457b23710eec88ca44d12e46f7c2f134152"
SRC_BANK_SHA = "b939538debe98ea311272c27ded0be99cd35aef89f175571d29094b192d010a4"

# D72: sounds_common section-1 (leaf.bank container relocation list).
BUDU_LEAF = 0x3A80D69F
RAY_LEAF = 0x70AF47E1
BUDU_CONT_KEY = 0x4309E344
RAY_CONT_KEY = 0x5AD782C9
SEC1_COUNT_BEFORE = 51814
SEC1_LAST_BEFORE = 0x922E92
BUDU_CONT_RELOC_FILE = 0x922E92
RAY_CONT_RELOC_FILE = 0x922EC0
BUDU_BANK_ID = 4990
RAY_BANK_ID = 4991
STOCK_DISTINCT_BANK_IDS = 4991
SRC_SREF_COUNT = 198195
SRC_EXT_REL_COUNT = 363168

# D73: our class-16 category pairs.
OUR_STATION = 0xEC536D31
PAIR_R1 = 178
OLD_R2 = 10361
NEW_R2 = 10485
PAIRS_COUNT = 10
SILENT_CLASS22_HASH = 0xE8110925
SILENT_SOUND_HASH = 0xE38FCF16

# D26: RTT / AWC trackid and label keys.
MK_TRACKID = 0xA6D93246
BUDU_TRACKID = 1003
RAY_TRACKID = 1005
BUDU_RTT_HASH = 0xA0DB2C35
RAY_RTT_HASH = 0x0A554F83
BUDU_TITLE_GLOBAL = "0x7D90A808"
RAY_TITLE_GLOBAL = "0x3AB8B6E1"
STATION_NAME_GLOBAL = "0x2EEBD017"
STOCK_TRACKID_CHECK_KEY = "0xDE689594"  # joaat("7013S") = 'Good 4 U' in stock trackid.zldbmt

LOCALES = (
    "american", "brazilian", "chinesesimp", "chinesetrad", "french", "german",
    "italian", "japanese", "korean", "mexican", "polish", "russian", "spanish",
)


def label_keys() -> dict[str, str]:
    """Map stock-RTT label key strings to source of their value."""
    k1003s = f"0x{na.joaat(f'{BUDU_TRACKID}S'):08X}"
    k1003a = f"0x{na.joaat(f'{BUDU_TRACKID}A'):08X}"
    k1005s = f"0x{na.joaat(f'{RAY_TRACKID}S'):08X}"
    k1005a = f"0x{na.joaat(f'{RAY_TRACKID}A'):08X}"
    assert (k1003s, k1003a, k1005s, k1005a) == ("0x6AFEAE2D", "0xF0FBBA4D", "0x6EA6EDA0", "0xAEAAED9F")
    return {
        k1003s: BUDU_TITLE_GLOBAL,
        k1003a: STATION_NAME_GLOBAL,
        k1005s: RAY_TITLE_GLOBAL,
        k1005a: STATION_NAME_GLOBAL,
    }


def trackid_rel(loc: str, entry: str) -> str:
    return f"data.rpf/data/lang/{loc}_final.rpf/{entry}"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _remove_tree_safely(path: Path, allowed_parent: Path, prefix: str) -> None:
    """Remove a temp tree under work/ without letting trash-shim resurrect big files.

    Renames into OS %TEMP% first (same volume C:, atomic metadata move, native DeleteFile
    afterwards). Strictly guarded to children of allowed_parent starting with prefix.
    """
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


def section1_span(raw: bytes, m: na.Meta) -> tuple[int, int, list[int], int]:
    """Return (sec1_count_file_offset, count, entries, end_offset_in_file) for schema 166.

    Tail starts at m.index_end and is laid out as:
      sec0: u32 n0 + n0*u32   (stock/ours: n0 == 0)
      sec1: u32 c1 + c1*u32   (leaf.bank container file offsets, strictly ascending)
      sec2: u32 n2 + n2*u32
      sref: u32 ns + ns*(u32 hash, u32 kind)
      ext_rel: u32 nr + nr*u32 (to EOF)
    """
    if m.schema != na.SCHEMA_SOUNDS:
        raise na.NativeError(f"expected schema 166 sounds_common, got {m.schema}")
    n0 = na.u32(raw, m.index_end)
    s1_cnt_off = m.index_end + 4 + 4 * n0
    c1 = na.u32(raw, s1_cnt_off)
    end_off = s1_cnt_off + 4 + 4 * c1
    if c1 == 0 or end_off > len(raw):
        raise na.NativeError(f"invalid section 1 count {c1} (end_off={end_off})")
    entries = list(struct.unpack_from(f"<{c1}I", raw, s1_cnt_off + 4))
    if entries != sorted(set(entries)):
        raise na.NativeError("section 1 entries are not strictly ascending")
    # Prove exact boundary: section 2 immediately after section 1, then sref at sound_ref_table offset.
    ref, _ = na.sound_ref_table(m)
    tail_s2_off = end_off - m.index_end
    n2 = na.u32(m.tail, tail_s2_off)
    if tail_s2_off + 4 + 4 * n2 != ref:
        raise na.NativeError(f"section 2 does not end at sref (s2_end={tail_s2_off + 4 + 4 * n2}, ref={ref})")
    return s1_cnt_off, c1, entries, end_off


def patch_sounds(raw: bytes) -> tuple[bytes, dict]:
    m = na.Meta(raw, "v0.44.0-sounds")
    if len(m.data) != 0x922ECB:
        raise na.NativeError(f"unexpected sounds data_len {len(m.data):#x}")
    _, n_rel, rel = b44.ext_rel_span(m)
    if n_rel != SRC_EXT_REL_COUNT:
        raise na.NativeError(f"expected source ext_rel count {SRC_EXT_REL_COUNT}, got {n_rel}")
    rel_set = set(rel)
    for off in (0x922EBA, 0x922ECB, 0x922ECF, 0x922E8C, 0x922E9D, 0x922EA1):
        if off not in rel_set:
            raise na.NativeError(f"expected v0.44.0/v0.43.0 ext_rel offset missing: {off:#x}")

    _, srows = na.sound_ref_table(m)
    if len(srows) != SRC_SREF_COUNT:
        raise na.NativeError(f"unexpected sref count {len(srows)} != {SRC_SREF_COUNT}")

    b_leaf_off = m.objects[m.by_hash[BUDU_LEAF]].off
    r_leaf_off = m.objects[m.by_hash[RAY_LEAF]].off
    budu_f2 = 8 + b_leaf_off + 2
    ray_f2 = 8 + r_leaf_off + 2
    if budu_f2 != BUDU_CONT_RELOC_FILE or na.u32(raw, budu_f2) != BUDU_CONT_KEY:
        raise na.NativeError("budu leaf +2 container field mismatch")
    if ray_f2 != RAY_CONT_RELOC_FILE or na.u32(raw, ray_f2) != RAY_CONT_KEY:
        raise na.NativeError("rayskiye leaf +2 container field mismatch")

    s1_cnt_off, c1, entries, end_off = section1_span(raw, m)
    if c1 != SEC1_COUNT_BEFORE or entries[-1] != SEC1_LAST_BEFORE:
        raise na.NativeError(f"unexpected section 1 head/tail state: c1={c1}, last={entries[-1] if entries else None:#x}")
    if RAY_CONT_RELOC_FILE in entries or SEC1_LAST_BEFORE in (0x922EC0,):
        raise na.NativeError("rayskiye +2 offset already present in section 1 (refusing duplicate)")
    n2_before = na.u32(raw, end_off)
    ref_before, _ = na.sound_ref_table(m)

    keys_before = r78.reloc_keys(raw)
    ids_before = r78.intern_ids(keys_before)
    if (len(ids_before) != STOCK_DISTINCT_BANK_IDS or ids_before.get(BUDU_CONT_KEY) != BUDU_BANK_ID
            or RAY_CONT_KEY in ids_before):
        raise na.NativeError("unexpected source container-id interning map")

    out = (raw[:s1_cnt_off]
           + struct.pack("<I", c1 + 1)
           + raw[s1_cnt_off + 4:end_off]
           + struct.pack("<I", RAY_CONT_RELOC_FILE)
           + raw[end_off:])
    if len(out) - len(raw) != 4:
        raise na.NativeError(f"file size delta {len(out) - len(raw)} != 4")

    after = na.Meta(out, "v0.45.0-sounds")
    _, after_n_rel, after_rel = b44.ext_rel_span(after)
    if after_n_rel != n_rel or after_rel != rel:
        raise na.NativeError("read-back ext_rel changed (must be identical 363168 offsets)")
    if (after.data != m.data or after.index != m.index or after.tables != m.tables
            or after.raw[:m.index_end] != raw[:m.index_end]):
        raise na.NativeError("header / data / tables / index changed")
    ref_after, srows_after = na.sound_ref_table(after)
    if srows_after != srows or ref_after != ref_before + 4:
        raise na.NativeError("sref rows changed or sref shift != +4")
    # Section 2 block between section-1 end and sref must be byte-identical after the +4 shift.
    s2_old = m.tail[end_off - m.index_end:ref_before]
    s2_new = after.tail[(end_off + 4) - m.index_end:ref_after]
    if s2_new != s2_old or na.u32(out, end_off + 4) != n2_before:
        raise na.NativeError("section 2 changed")

    s1_cnt_after, c1_after, entries_after, end_after = section1_span(out, after)
    if s1_cnt_after != s1_cnt_off or c1_after != c1 + 1 or entries_after != entries + [RAY_CONT_RELOC_FILE]:
        raise na.NativeError("read-back section 1 entries mismatch")

    census_after = b44.missing_pair_relocs(after)
    if census_after["class8_missing_sref_reloc"] or census_after["leaf_missing_def_relocs"]:
        raise na.NativeError(f"census still missing ext_rel relocations: {census_after}")

    keys_after = r78.reloc_keys(out)
    ids_after = r78.intern_ids(keys_after)
    if (set(ids_after) - set(ids_before) != {RAY_CONT_KEY}
            or len(ids_after) != len(ids_before) + 1
            or any(ids_after[k] != v for k, v in ids_before.items())):
        raise na.NativeError("intern_ids changed existing container ids (must only add rayskiye key -> 4991)")
    if ids_after[RAY_CONT_KEY] != RAY_BANK_ID or ids_after[BUDU_CONT_KEY] != BUDU_BANK_ID:
        raise na.NativeError(f"unexpected bank ids: rayskiye={ids_after.get(RAY_CONT_KEY)}, budu={ids_after.get(BUDU_CONT_KEY)}")

    info = dict(
        sha256_before=sha(raw), sha256_after=sha(out),
        size_before=len(raw), size_after=len(out), size_delta=len(out) - len(raw),
        data_len=len(m.data), index_count=len(m.index), sref_count=len(srows_after),
        ext_rel_count=n_rel, ext_rel_unchanged=True, section2_count=n2_before, section2_unchanged=True,
        sec1_count_before=c1, sec1_count_after=c1_after,
        sec1_last_before_hex=f"0x{entries[-1]:x}", sec1_added_offset_hex=f"0x{RAY_CONT_RELOC_FILE:x}",
        sec1_new_last_offset_hex=f"0x{entries_after[-1]:x}",
        rayskiye_container_key_hex=f"0x{RAY_CONT_KEY:08x}", budu_container_key_hex=f"0x{BUDU_CONT_KEY:08x}",
        distinct_bank_ids_before=len(ids_before), distinct_bank_ids_after=len(ids_after),
        rayskiye_bank_id=ids_after[RAY_CONT_KEY], budu_bank_id=ids_after[BUDU_CONT_KEY],
        existing_bank_ids_all_unchanged=True, data_index_tables_unchanged=True,
        census_missing_class8=0, census_missing_leaf=0,
    )
    return out, info


def patch_music_common(raw: bytes) -> tuple[bytes, dict]:
    m = na.Meta(raw, "v0.44.0-music")
    if m.schema != na.SCHEMA_MUSIC:
        raise na.NativeError(f"expected schema 86 music_common, got {m.schema}")
    rel_set = set(m.ext_rel)
    buf = bytearray(raw)
    patched_u32: dict[int, int] = {}  # file_offset -> expected u32 value after patch

    # --- D73: our class-16 second pair elements -> silent stock class-22 row 10485 ---
    o16 = m.objects[m.by_hash[OUR_STATION]]
    if o16.cls != 16 or o16.size < 0x178:
        raise na.NativeError("our class-16 object missing or wrong size")
    b16 = m.obj_bytes(o16)
    npairs = struct.unpack_from("<I", b16, 0x124)[0]
    if npairs != PAIRS_COUNT:
        raise na.NativeError(f"expected {PAIRS_COUNT} category pairs, got {npairs}")

    if m.ext[NEW_R2][0] != SILENT_CLASS22_HASH or m.ext[NEW_R2][1] != 4:
        raise na.NativeError(f"ext row {NEW_R2} is not kind-4 silent class-22: {m.ext[NEW_R2]}")
    o22 = m.objects[m.by_hash[SILENT_CLASS22_HASH]]
    if o22.cls != 22:
        raise na.NativeError("0xE8110925 is not class 22")
    b22 = m.obj_bytes(o22)
    srow = struct.unpack_from("<I", b22, 8)[0]
    if m.ext[srow][0] != SILENT_SOUND_HASH or (8 + o22.off + 8) not in rel_set:
        raise na.NativeError("silent class-22 sound ref does not resolve to 0xE38FCF16 via relocated ext row")
    for ho in (0x10, 0x18, 0x24, 0x70, 0x8C, 0xD8, 0xF4):
        if struct.unpack_from("<I", b22, ho)[0] != 0xFFFFFFFF:
            raise na.NativeError(f"silent class-22 handle slot +{ho:#x} is not 0xFFFFFFFF")
    if struct.unpack_from("<i", b22, 0x1C)[0] != 0:
        raise na.NativeError("silent class-22 clock offset +0x1C is not 0")

    d73_offsets: list[int] = []
    for i in range(PAIRS_COUNT):
        f1, f2 = 0x128 + 8 * i, 0x12C + 8 * i
        r1, r2 = struct.unpack_from("<II", b16, f1)
        if r1 != PAIR_R1 or r2 != OLD_R2:
            raise na.NativeError(f"pair {i} is {(r1, r2)}, expected ({PAIR_R1}, {OLD_R2})")
        off1, off2 = 8 + o16.off + f1, 8 + o16.off + f2
        if off2 not in rel_set or off1 not in rel_set:
            raise na.NativeError(f"pair {i} offsets must already be in music_common.ext_rel")
        struct.pack_into("<I", buf, off2, NEW_R2)
        patched_u32[off2] = NEW_R2
        d73_offsets.append(off2)

    # --- D26: rayskiye RTT trackid 1003 -> 1005 (budu RTT stays 1003) ---
    rb_b = m.obj_bytes(m.objects[m.by_hash[BUDU_RTT_HASH]])
    if len(rb_b) != 20 or struct.unpack_from("<II", rb_b, 12) != (1, BUDU_TRACKID):
        raise na.NativeError("budu RTT_852BF263 shape/trackid unexpected (want ms_pos=1, key=1003)")
    o_rtt_r = m.objects[m.by_hash[RAY_RTT_HASH]]
    rb_r = m.obj_bytes(o_rtt_r)
    if len(rb_r) != 20 or rb_r != rb_b:
        raise na.NativeError("rayskiye RTT entry is not the expected 20-byte budu-identical template")
    off_rtt_key = 8 + o_rtt_r.off + 16
    struct.pack_into("<I", buf, off_rtt_key, RAY_TRACKID)
    patched_u32[off_rtt_key] = RAY_TRACKID

    out = bytes(buf)
    if len(out) != len(raw):
        raise na.NativeError("music_common size changed")
    # Every byte outside the 11 patched u32 fields must be identical, and each u32 field
    # must hold its exact intended value.
    allowed = set()
    for off in patched_u32:
        allowed.update(range(off, off + 4))
    diff_bytes = [i for i in range(len(raw)) if raw[i] != out[i]]
    if not set(diff_bytes).issubset(allowed):
        raise na.NativeError("bytes outside patched u32 fields changed in music_common")
    for off, want in patched_u32.items():
        if struct.unpack_from("<I", out, off)[0] != want:
            raise na.NativeError(f"u32 read-back mismatch at file offset {off}")

    after = na.Meta(out, "v0.45.0-music")
    if (after.index != m.index or after.tables != m.tables or after.sections != m.sections
            or after.ext != m.ext or after.ext_rel != m.ext_rel or after.tail != m.tail):
        raise na.NativeError("music_common index / tables / sections / ext / ext_rel / tail changed")
    if after.data == m.data:
        raise na.NativeError("music_common data did not change")

    ba16 = after.obj_bytes(after.objects[after.by_hash[OUR_STATION]])
    pairs_after = [struct.unpack_from("<II", ba16, 0x128 + 8 * i) for i in range(10)]
    if pairs_after != [(PAIR_R1, NEW_R2)] * 10:
        raise na.NativeError(f"read-back class-16 pairs wrong: {set(pairs_after)}")
    ra_r = after.obj_bytes(after.objects[after.by_hash[RAY_RTT_HASH]])
    ra_b = after.obj_bytes(after.objects[after.by_hash[BUDU_RTT_HASH]])
    if struct.unpack_from("<II", ra_r, 12) != (1, RAY_TRACKID):
        raise na.NativeError("read-back rayskiye RTT ms_pos/trackid mismatch")
    if ra_b != rb_b:
        raise na.NativeError("budu RTT bytes changed")

    info = dict(
        sha256_before=sha(raw), sha256_after=sha(out),
        size_before=len(raw), size_after=len(out), size_delta=0,
        raw_bytes_changed_count=len(diff_bytes), changed_byte_offsets=diff_bytes,
        pairs_changed=10, pair_second_offset_file_list=d73_offsets,
        pairs_before=[PAIR_R1, OLD_R2], pairs_after=[PAIR_R1, NEW_R2],
        silent_class22_hash=f"0x{SILENT_CLASS22_HASH:08x}", silent_sound_hash=f"0x{SILENT_SOUND_HASH:08x}",
        silent_sound_ext_row=srow, all_10_offsets_in_ext_rel=True,
        stock_class16_and_shared_class23_untouched=True,
        rayskiye_rtt_hash=f"0x{RAY_RTT_HASH:08x}", rayskiye_rtt_trackid_file_offset=off_rtt_key,
        rayskiye_rtt_trackid_before=BUDU_TRACKID, rayskiye_rtt_trackid_after=RAY_TRACKID,
        rayskiye_rtt_ms_pos=1, budu_rtt_unchanged=True,
        index_tables_ext_ext_rel_tail_unchanged=True,
    )
    return out, info


def awc_trackid_offset_and_value(raw: bytes) -> tuple[int, float]:
    key = struct.pack("<I", MK_TRACKID)
    first = raw.find(key)
    if first == -1 or raw.find(key, first + 1) != -1:
        raise na.NativeError("AWC MK_TRACKID key (0xA6D93246) must occur exactly once")
    voff = first + 4
    (val,) = struct.unpack_from("<f", raw, voff)
    return voff, val


def patch_rayskiye_awc(raw: bytes) -> tuple[bytes, dict]:
    if len(raw) != 4768224:
        raise na.NativeError(f"unexpected rayskiye AWC size {len(raw)}")
    voff, val = awc_trackid_offset_and_value(raw)
    if val != float(BUDU_TRACKID):
        raise na.NativeError(f"rayskiye AWC MK_TRACKID expected {BUDU_TRACKID}.0, got {val}")
    buf = bytearray(raw)
    struct.pack_into("<f", buf, voff, float(RAY_TRACKID))
    out = bytes(buf)
    if len(out) != len(raw):
        raise na.NativeError("AWC size changed")
    outside = [i for i in range(voff - 8, voff + 12)
               if not (voff <= i < voff + 4) and out[i] != raw[i]]
    diff = [i for i in range(len(raw)) if out[i] != raw[i]]
    if outside or any(not (voff <= i < voff + 4) for i in diff):
        raise na.NativeError("bytes outside MK_TRACKID float field changed in rayskiye AWC")
    voff2, val2 = awc_trackid_offset_and_value(out)
    if voff2 != voff or val2 != float(RAY_TRACKID):
        raise na.NativeError("AWC read-back MK_TRACKID mismatch")
    return out, dict(
        sha256_before=sha(raw), sha256_after=sha(out),
        size_before=len(raw), size_after=len(out), size_delta=0,
        mk_trackid_key_file_offset=voff - 4, mk_trackid_float_file_offset=voff,
        value_before=val, value_after=val2,
        raw_bytes_changed_count=len(diff), changed_byte_offsets=diff,
        note="float patched for consistency; RTT is authoritative (class-32 sets +0x3A1=1)",
    )


def _read_trackid_from_cache(cache_dir: Path, loc: str) -> dict:
    base = cache_dir / f"{loc}_final.rpf"
    matches = sorted(base.rglob("trackid.zldbmt.json")) if base.is_dir() else []
    if len(matches) != 1:
        matches = sorted(p for p in cache_dir.rglob("trackid.zldbmt.json")
                         if p.parts and f"{loc}_final.rpf" in p.parts)
    if len(matches) != 1:
        raise na.NativeError(f"trackid cache for {loc}: expected 1 file, found {len(matches)}")
    return json.loads(matches[0].read_text(encoding="utf-8"))


def load_stock_trackids(game: Path, vicerpf: Path, locales=LOCALES,
                        cache_dir: Path | None = None) -> tuple[dict[str, dict], str]:
    """Load full stock trackid tables (1703 keys each) per locale.

    With cache_dir=None (default), extracts read-only from the game via `vicerpf convert`
    into a temporary directory in OS %TEMP% (native cleanup, no workspace trash shim).
    Never writes anything into the game folder.
    """
    out: dict[str, dict] = {}
    source = "vicerpf convert from game (read-only) into OS %TEMP%"
    if cache_dir is not None:
        for loc in locales:
            out[loc] = _read_trackid_from_cache(cache_dir, loc)
        source = f"trackid cache {cache_dir}"
    else:
        if not vicerpf.is_file():
            raise na.NativeError(f"vicerpf executable not found: {vicerpf}")
        with tempfile.TemporaryDirectory(prefix="v45_trackid_") as tmp:
            troot = Path(tmp)
            for loc in locales:
                entry = game / f"data.rpf/data/lang/{loc}_final.rpf/trackid.zldbmt"
                odir = troot / loc
                odir.mkdir(parents=True, exist_ok=True)
                r = subprocess.run(
                    [str(vicerpf), "convert", str(entry), "-o", str(odir)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                )
                if r.returncode != 0:
                    raise na.NativeError(f"vicerpf convert failed for {loc}: {r.stdout}\n{r.stderr}")
                found = list(odir.rglob("trackid.zldbmt.json"))
                if len(found) != 1:
                    raise na.NativeError(f"expected 1 converted trackid for {loc}, found {len(found)}")
                out[loc] = json.loads(found[0].read_text(encoding="utf-8"))

    new_keys = set(label_keys())
    counts = set()
    key_sets = []
    for loc, d in out.items():
        if not isinstance(d, dict):
            raise na.NativeError(f"{loc}: stock trackid JSON is not an object")
        if STOCK_TRACKID_CHECK_KEY not in d:
            raise na.NativeError(f"{loc}: stock trackid missing reference key {STOCK_TRACKID_CHECK_KEY}")
        if "Good 4 U" not in d[STOCK_TRACKID_CHECK_KEY]:
            raise na.NativeError(f"{loc}: stock 7013S value does not look like 'Good 4 U': {d[STOCK_TRACKID_CHECK_KEY]!r}")
        if new_keys & set(d):
            raise na.NativeError(f"{loc}: new label keys collide with stock trackid labels")
        counts.add(len(d))
        key_sets.append(frozenset(d))
    if counts != {1703} or len(set(key_sets)) != 1:
        raise na.NativeError(f"stock trackid tables differ across locales: counts={counts}, unique keysets={len(set(key_sets))}")
    return out, source


def patch_labels(stage: Path, stock_trackids: dict[str, dict]) -> dict:
    lk = label_keys()
    per_loc = {}
    all_counts = set()
    for loc in LOCALES:
        if loc not in stock_trackids:
            raise na.NativeError(f"missing stock trackid data for locale {loc}")
        stock_t = stock_trackids[loc]
        gpath = stage / trackid_rel(loc, "global.zldbmt.json")
        if not gpath.is_file():
            raise na.NativeError(f"staged global.zldbmt.json missing for {loc}")
        g = json.loads(gpath.read_text(encoding="utf-8"))
        for gk in (BUDU_TITLE_GLOBAL, RAY_TITLE_GLOBAL, STATION_NAME_GLOBAL):
            if gk not in g:
                raise na.NativeError(f"{loc}: staged global label {gk} missing")
        artist = g[STATION_NAME_GLOBAL]
        new_labels = {
            k: (artist if src == STATION_NAME_GLOBAL else g[src]) for k, src in lk.items()
        }
        if any(k in g or k in stock_t for k in new_labels):
            raise na.NativeError(f"{loc}: new label keys already present (refusing overwrite)")

        new_g = dict(sorted({**g, **new_labels}.items()))
        if len(new_g) != len(g) + 4 or any(new_g[k] != v for k, v in g.items()):
            raise na.NativeError(f"{loc}: global label merge lost stock entries")
        gpath.write_text(json.dumps(new_g, indent=2, ensure_ascii=False), encoding="utf-8")

        new_t = dict(sorted({**stock_t, **new_labels}.items()))
        if (len(new_t) != len(stock_t) + 4
                or any(new_t[k] != v for k, v in stock_t.items())):
            raise na.NativeError(f"{loc}: trackid label merge lost stock entries")
        tpath = stage / trackid_rel(loc, "trackid.zldbmt.json")
        tpath.write_text(json.dumps(new_t, indent=2, ensure_ascii=False), encoding="utf-8")

        # Read-back from disk, not from memory.
        rb_t = json.loads(tpath.read_text(encoding="utf-8"))
        rb_g = json.loads(gpath.read_text(encoding="utf-8"))
        if rb_t != new_t or rb_g != new_g:
            raise na.NativeError(f"{loc}: label JSON disk read-back mismatch")
        all_counts.add((len(rb_t), len(rb_g)))
        per_loc[loc] = dict(
            trackid_keys=len(rb_t), global_keys=len(rb_g),
            stock_7013S_preserved=rb_t[STOCK_TRACKID_CHECK_KEY],
        )
    return dict(
        locales=list(LOCALES), locale_count=len(LOCALES),
        added_keys=new_labels,
        added_key_sources={k: src for k, src in lk.items()},
        trackid_key_counts=sorted({c[0] for c in all_counts}),
        stock_trackid_keys_preserved=1703,
        per_locale=per_loc,
    )


def build(src: Path, dst: Path, game: Path = DEFAULT_GAME, vicerpf: Path = DEFAULT_VICERPF,
          trackid_cache: Path | None = None) -> dict:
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
    raw_ray_awc = (src / RAY_AWC).read_bytes()
    raw_budu_awc = (src / BUDU_AWC).read_bytes()
    raw_bank = (src / BANK_SIZES).read_bytes()

    for label, raw, want_sha in (
        (SOUNDS, raw_sounds, SRC_SOUNDS_SHA),
        (MUSIC, raw_music, SRC_MUSIC_SHA),
        (RAY_AWC, raw_ray_awc, SRC_RAY_AWC_SHA),
        (BUDU_AWC, raw_budu_awc, SRC_BUDU_AWC_SHA),
        (BANK_SIZES, raw_bank, SRC_BANK_SHA),
    ):
        if sha(raw) != want_sha:
            raise na.NativeError(f"source file {label} SHA256 does not match verified v0.44.0")

    _, budu_awc_tid = awc_trackid_offset_and_value(raw_budu_awc)
    if budu_awc_tid != float(BUDU_TRACKID):
        raise na.NativeError(f"budu AWC MK_TRACKID expected {BUDU_TRACKID}.0, got {budu_awc_tid}")

    stock_trackids, tid_source = load_stock_trackids(game, vicerpf, cache_dir=trackid_cache)
    # Cross-check against earlier RE cache when present (analysis provenance consistency).
    re_cache = WORK / "re" / "trackid_all"
    if trackid_cache is None and (re_cache / "russian_final.rpf").is_dir():
        for loc in LOCALES:
            if _read_trackid_from_cache(re_cache, loc) != stock_trackids[loc]:
                raise na.NativeError(f"fresh stock trackid for {loc} differs from RE cache {re_cache}")

    new_sounds, s_info = patch_sounds(raw_sounds)
    new_music, m_info = patch_music_common(raw_music)
    new_ray_awc, a_info = patch_rayskiye_awc(raw_ray_awc)

    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp_outer = Path(tempfile.mkdtemp(prefix="t_b45_outer_", dir=dst.parent))
    try:
        stage = tmp_outer / "copy"
        shutil.copytree(src, stage)
        (stage / SOUNDS).write_bytes(new_sounds)
        (stage / MUSIC).write_bytes(new_music)
        (stage / RAY_AWC).write_bytes(new_ray_awc)
        l_info = patch_labels(stage, stock_trackids)

        manifest["version"] = DST_VERSION
        manifest["description"] = (
            "POSHLAYA MOLLY / session 113 / run 59: v0.44.0 + the three fixes the owner requested "
            "together. D72 (rayskiye silent): sounds_common section-1 leaf.bank container relocation "
            "list appends file offset 0x922EC0 (rayskiye leaf 0x70AF47E1 +2, key 0x5AD782C9) so runtime "
            "leaf+2 becomes container id 4991 (0x137F) instead of raw key; count 51814 -> 51815 (+4 B), "
            "all existing bank ids 0..4990 (incl. budu 4990), data, tables, index, section 2, sref and "
            "v0.44.0 ext_rel unchanged. D73 (DJ stinger transitions): our own class-16 0xEC536D31 10 "
            "category-pair second elements +0x12C+8*i (all already in ext_rel) changed from row 10361 "
            "(Flash FM DJ class-23 pool) to stock silent class-22 row 10485 (0xE8110925, sound ref "
            "0xE38FCF16, all handle slots 0xFFFFFFFF, clock offset 0 ms) -> type=3 creates no stinger "
            "voice/provider, no ducking, no clock shift, clean state-5 end; music_common size, index, "
            "tables, ext, ext_rel byte-identical, stock Flash FM objects untouched. D26 (track title): "
            "rayskiye trackid 1003 -> 1005 (RTT_0A554F83 +16 and rayskiye AWC MK_TRACKID float; budu "
            "stays 1003); all 13 locales get full stock trackid.zldbmt (all 1703 stock labels kept) "
            "plus 4 new keys (0x6AFEAE2D, 0xF0FBBA4D, 0x6EA6EDA0, 0xAEAAED9F) for titles and artist, "
            "and the same 4 keys in global.zldbmt.json. AWC sizes/loudness, BankSizes and budu AWC unchanged."
        )
        manifest["files"] = sorted(k for k in b41.tree(stage) if k != MAN)
        (stage / MAN).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        after_tree = b41.tree(stage)
        common = set(before_tree) & set(after_tree)
        changed = sorted(k for k in common if before_tree[k] != after_tree[k])
        added = sorted(set(after_tree) - set(before_tree))
        removed = sorted(set(before_tree) - set(after_tree))
        exp_changed = sorted([SOUNDS, MUSIC, RAY_AWC, MAN] + [trackid_rel(loc, "global.zldbmt.json") for loc in LOCALES])
        exp_added = sorted(trackid_rel(loc, "trackid.zldbmt.json") for loc in LOCALES)
        if changed != exp_changed or added != exp_added or removed != []:
            raise na.NativeError(f"unexpected tree diff: changed={changed} added={added} removed={removed}")
        if (after_tree[SOUNDS] != sha(new_sounds) or after_tree[MUSIC] != sha(new_music)
                or after_tree[RAY_AWC] != sha(new_ray_awc)):
            raise na.NativeError("staged payload sha mismatch after write")
        if sorted(manifest["files"]) != sorted(k for k in after_tree if k != MAN):
            raise na.NativeError("manifest files list mismatch with staged files")
        stage.rename(dst)
    except BaseException:
        _remove_tree_safely(tmp_outer, dst.parent, "t_b45_outer_")
        raise
    _remove_tree_safely(tmp_outer, dst.parent, "t_b45_outer_")

    return dict(
        status="STAGED_ONLY", src=str(src), dst=str(dst), version=DST_VERSION,
        changed=changed, added=added, removed=removed, files=len(after_tree),
        manifest_files_count=len(manifest["files"]),
        readback="PASS", tree_readback="PASS",
        source_sha256_verified=dict(
            sounds=SRC_SOUNDS_SHA, music=SRC_MUSIC_SHA, rayskiye_awc=SRC_RAY_AWC_SHA,
            budu_awc=SRC_BUDU_AWC_SHA, bank_sizes=SRC_BANK_SHA,
        ),
        budu_awc_unchanged=True, bank_sizes_unchanged=True,
        sounds=s_info, music=m_info, rayskiye_awc=a_info,
        labels=dict(source=tid_source, **l_info),
        run59_observables=[
            "D72: probe p1c0=0x137f appears and rayskiye stops dying with kill(reason=2) "
            "(kill reason=2 caller=0x12775c with station=0xec536d31 -> 0 expected, or only rare non-radiostation); "
            "rayskiye track ('Райские цветы' / RTT key 1005) reaches state=5 and plays to natural end (kill=7).",
            "D73: type=3 setups still occur in transition windows but play NO DJ stinger voice (no 3.3-6.5 s "
            "audible stinger windows, silent 0xE38FCF16 resolves immediately, no ducking); music handovers between "
            "D1 and D2 carry both tracks without DJ voice-overs.",
            "D26: HUD shows track title ('Буду твоим пёсиком' or 'Райские цветы') and artist ('POSHLAYA MOLLY') "
            "for trackid 1003 and 1005 respectively (keys 0x6AFEAE2D/0xF0FBBA4D and 0x6EA6EDA0/0xAEAAED9F).",
        ],
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=WORK / "session112/staging-v0.44.0")
    ap.add_argument("--dst", type=Path, default=WORK / "session113/staging-v0.45.0")
    ap.add_argument("--report", type=Path, default=MOD / "evidence/run59/build-v0.45.0.json")
    ap.add_argument("--game", type=Path, default=DEFAULT_GAME)
    ap.add_argument("--vicerpf", type=Path, default=DEFAULT_VICERPF)
    ap.add_argument("--trackid-cache", type=Path, default=None,
                    help="optional pre-extracted trackid_all directory (default: vicerpf convert from game)")
    a = ap.parse_args()
    info = build(a.src, a.dst, game=a.game, vicerpf=a.vicerpf, trackid_cache=a.trackid_cache)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(info, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(f"STAGED {info['dst']} v{info['version']}")
    print(f"  changed: {len(info['changed'])} files; added: {len(info['added'])} files; removed: {len(info['removed'])}")
    print(f"  manifest files: {info['manifest_files_count']}; trackid keys/locale: {info['labels']['trackid_key_counts']}")
    print(f"  sounds sec1: {info['sounds']['sec1_count_before']} -> {info['sounds']['sec1_count_after']}, "
          f"rayskiye bank id: {info['sounds']['rayskiye_bank_id']}")
    print(f"report: {a.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
