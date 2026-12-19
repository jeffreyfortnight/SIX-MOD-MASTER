#!/usr/bin/env python3
"""Build the v0.25.0 experiment on top of a v0.24.0 staging folder (session 52).

Hypothesis under test (run 15 confirmed the mechanism):
  v0.24.0 pointed ALL 19 class-16 content slots at our tracklist and ALL 10 category
  pairs at music.  At runtime the station then owns only ONE wrapper (music), so
  category_avail/weighted_list return only music (0x2be42a81), program_select never
  picks a non-music category, every type-1 stream entry gets w44=0x0101, the station
  never gets a second type-1 stream object and branch 4 of tick 0x2199c0 (class-208,
  the voice stream) never fires -> silence.

  v0.25.0 is the run-8 (v0.18.0) slot/pair layout combined with the v0.22-v0.24 fixes:
    * our tracklist (byte1=0x04 eligible, +0x08 row -> music category) stays in the
      7 stock MUSIC slots (0-4, 12, 13);
    * the 12 stock non-music tracklists of Flash FM are restored in the other slots
      (5-11, 14-18), so wrappers for advert/0x68dcf72c/0xaca2a0c4/... exist again and
      weighted_list has several entries (run 15 control: list_count=4);
    * the 10 category pairs are Flash FM's original pairs again (as in v0.18.0).
  Expected: our station creates class-208 and plays; music picks should use our TL
  (wrapper with 2 tracks), non-music picks will still use Flash FM content (interim
  step - our own non-music TLs are the next wall after this one).

Only the 19 slot refs and 10 pair refs of OUR class-16 clone change; stock objects,
class-14, class-30, our TL, sounds, BankSizes, pack, texts and icon are untouched.
Fail-closed: every row is resolved to its hash and checked before writing.

Usage:
  python build_v0250.py [--src work/konchelga-native/staging-v0.24.0]
                        [--dst work/konchelga-native/staging-v0.25.0]
                        [--report evidence/build-v0250.json]
"""
from __future__ import annotations
import argparse, hashlib, json, shutil, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO = MOD.parents[1]
sys.path.insert(0, str(HERE))
import native_author as na

MUSIC_ENTRY = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
STATION_HASH = na.joaat("radio_konchelga_fm")
TL_HASH = na.joaat("konchelga_fm_music_tracklist")
CLASS14_HASH = na.CLASS14_HASH
CLASS30_HASH = 0x230ACF1D

# (slot index, external-row index, expected resolved hash, kind)
OUR_SLOTS = [0, 1, 2, 3, 4, 12, 13]
STOCK_TL_ROWS = {
    5: (10347, 0xFD40959F), 6: (10348, 0xD96FFB9D), 7: (10349, 0x03988039),
    8: (10350, 0x552339EA), 9: (10351, 0x37AA8946), 10: (10352, 0xB615C84E),
    11: (10353, 0xE3E4C682), 14: (10356, 0x6A034479), 15: (10357, 0x51B63100),
    16: (10358, 0x42D14038), 17: (10359, 0xF16BFE18), 18: (10360, 0x1A2E0C1D),
}
# Flash FM's original 10 class-16 category pairs (cat row, cat hash, class-23 row, class-23 hash)
STOCK_PAIRS = [
    (178, 0x2BE42A81, 10361, 0x27E7EF58),   # music
    (9049, 0x949F37D0, 10274, 0x2C638F55),  # advert
    (10272, 0x68DCF72C, 10273, 0x3B02BC4E),
    (10270, 0xACA2A0C4, 10271, 0x33A588CC),
    (8870, 0xF2E0DEB8, 9938, 0xBDAC3B09),
    (9276, 0x2BCBAE7C, 10273, 0x3B02BC4E),
    (10362, 0x56F6AB6F, 10273, 0x3B02BC4E),
    (10363, 0x6B540834, 10273, 0x3B02BC4E),
    (9766, 0xEF7FF3E4, 10271, 0x33A588CC),
    (9768, 0x4888D0AB, 10271, 0x33A588CC),
]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def resolve(m: na.Meta, row: int) -> int:
    if not (0 <= row < len(m.ext)):
        raise na.NativeError(f"external row {row} out of range")
    return m.ext[row][0]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(REPO / "work/konchelga-native/staging-v0.24.0"))
    ap.add_argument("--dst", default=str(REPO / "work/konchelga-native/staging-v0.25.0"))
    ap.add_argument("--report", default=str(MOD / "evidence/build-v0250.json"))
    a = ap.parse_args()
    src, dst = Path(a.src), Path(a.dst)

    raw = (src / MUSIC_ENTRY).read_bytes()
    before = na.Meta(raw, "v0.24.0")
    if before.schema != na.SCHEMA_MUSIC:
        raise na.NativeError(f"expected schema 86 music resource, got {before.schema}")
    st = before.objects[before.by_hash[STATION_HASH]]
    tl = before.objects[before.by_hash[TL_HASH]]
    c14 = before.objects[before.by_hash[CLASS14_HASH]]
    if st.cls != 16 or c14.cls != 14:
        raise na.NativeError("unexpected station/class-14 class")
    if c14.size != na.CLASS14_SIZE_BASE + 4 or before.data[c14.off + 5] != 142:
        raise na.NativeError("class-14 is not the v0.24 142-ref shape")
    if tl.cls != 17 or before.data[tl.off + 1] != 0x04:
        raise na.NativeError("our tracklist is not the v0.22+ byte1=0x04 form")
    if struct.unpack_from("<I", before.data, tl.off + 0x48)[0] != 2:
        raise na.NativeError("our tracklist count is not 2")
    nslots = na.u32(before.data, st.off + 0x3C)
    npairs = na.u32(before.data, st.off + 0x124)
    if (nslots, npairs) != (19, 10):
        raise na.NativeError(f"unexpected clone shape {nslots}/{npairs}")
    c30_row = na.u32(before.data, st.off + 0x18)
    if resolve(before, c30_row) != CLASS30_HASH:
        raise na.NativeError("class-30 reference at +0x18 is not 0x230acf1d")

    # resolve and verify every target row BEFORE touching anything
    tl_row = None
    for row, (h, k) in enumerate(before.ext):
        if h == TL_HASH and k == 4:
            tl_row = row
            break
    if tl_row is None:
        raise na.NativeError("our tracklist external row not found")
    if resolve(before, tl_row) != TL_HASH:
        raise na.NativeError("our tracklist row does not resolve")
    for slot, (row, h) in STOCK_TL_ROWS.items():
        if resolve(before, row) != h or h not in before.by_hash:
            raise na.NativeError(f"stock TL row {row} for slot {slot} does not resolve to {h:#010x}")
        if before.objects[before.by_hash[h]].cls != 17:
            raise na.NativeError(f"stock TL 0x{h:08x} is not class 17")
    for i, (crow, ch, r23, h23) in enumerate(STOCK_PAIRS):
        if resolve(before, crow) != ch or ch not in before.by_hash:
            raise na.NativeError(f"pair {i}: category row {crow} does not resolve to {ch:#010x}")
        if resolve(before, r23) != h23:
            raise na.NativeError(f"pair {i}: class-23 row {r23} does not resolve to {h23:#010x}")
    if STOCK_PAIRS[0][1] != 0x2BE42A81 or resolve(before, 178) != 0x2BE42A81:
        raise na.NativeError("music category row 178 does not resolve to 0x2be42a81")

    data = bytearray(before.data)
    for i in range(nslots):
        off = st.off + 0x40 + 12 * i
        if i in OUR_SLOTS:
            struct.pack_into("<I", data, off, tl_row)
        else:
            struct.pack_into("<I", data, off, STOCK_TL_ROWS[i][0])
    for i in range(npairs):
        off = st.off + 0x128 + 8 * i
        crow, _, r23, _ = STOCK_PAIRS[i]
        struct.pack_into("<I", data, off, crow)
        struct.pack_into("<I", data, off + 4, r23)

    out = bytearray(raw)
    out[8:8 + before.data_len] = data
    out = bytes(out)
    after = na.Meta(out, "v0.25.0")

    # ---- fail-closed read-back -------------------------------------------------
    if after.schema != before.schema or after.ext != before.ext:
        raise na.NativeError("read-back: schema or external table changed")
    if after.tables != before.tables or after.sections != before.sections:
        raise na.NativeError("read-back: pre-index tables or sections changed")
    if after.ext_rel != before.ext_rel:
        raise na.NativeError("read-back: relocation set changed")
    if len(out) != len(raw):
        raise na.NativeError("read-back: file size changed")
    changed = set()
    for i in range(nslots):
        changed.update(range(0x40 + 12 * i, 0x44 + 12 * i))
    for i in range(npairs):
        changed.update(range(0x128 + 8 * i, 0x130 + 8 * i))
    st2 = after.objects[after.by_hash[STATION_HASH]]
    if st2.off != st.off or st2.size != st.size:
        raise na.NativeError("read-back: station object moved")
    for i in range(st.size):
        if i not in changed and after.data[st2.off + i] != before.data[st.off + i]:
            raise na.NativeError(f"read-back: station byte 0x{i:x} changed unexpectedly")
    for obj in before.objects:
        o2 = after.objects[after.by_hash[obj.hash]]
        if obj.hash == STATION_HASH:
            continue
        if o2.off != obj.off or after.obj_bytes(o2) != before.obj_bytes(obj):
            raise na.NativeError(f"read-back: object 0x{obj.hash:08x} changed")
    slots = []
    for i in range(nslots):
        off = st2.off + 0x40 + 12 * i
        row = na.u32(after.data, off)
        h = resolve(after, row)
        want = TL_HASH if i in OUR_SLOTS else STOCK_TL_ROWS[i][1]
        if h != want:
            raise na.NativeError(f"read-back: slot {i} -> 0x{h:08x}, expected 0x{want:08x}")
        slots.append({"slot": i, "row": row, "hash": f"0x{h:08x}", "ours": i in OUR_SLOTS})
    pairs = []
    for i in range(npairs):
        off = st2.off + 0x128 + 8 * i
        crow = na.u32(after.data, off)
        r23 = na.u32(after.data, off + 4)
        ch, h23 = resolve(after, crow), resolve(after, r23)
        if (ch, h23) != (STOCK_PAIRS[i][1], STOCK_PAIRS[i][3]):
            raise na.NativeError(f"read-back: pair {i} resolves to 0x{ch:08x}/0x{h23:08x}")
        pairs.append({"pair": i, "cat_hash": f"0x{ch:08x}", "c23_hash": f"0x{h23:08x}"})

    # ---- write staging folder ---------------------------------------------------
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    (dst / MUSIC_ENTRY).write_bytes(out)
    manifest = json.loads((dst / "vicerpf-mod.json").read_text(encoding="utf-8"))
    manifest["version"] = "0.25.0"
    manifest["description"] = (
        "POSHLAYA MOLLY v0.25.0 (session 52): run-15-confirmed fix - our tracklist (TL byte1=0x04, "
        "count 2) stays in the 7 music slots (0-4,12,13) and Flash FM's 12 stock tracklists + 10 "
        "category pairs are restored in the other slots, so non-music wrappers exist again "
        "(weighted_list > 1 -> second type-1 stream object -> branch 4 -> class-208). Class-14 142, "
        "class-30, sounds, BankSizes, AWC pack, texts and icon unchanged from v0.24.0."
    )
    (dst / "vicerpf-mod.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8")

    report = {
        "schema": "build-v0250/1",
        "session": 52,
        "status": "v0.25.0 built; slots/pairs = run-8 layout + v0.22-v0.24 fixes; runtime NOT proven",
        "src": str(src), "dst": str(dst),
        "music_sha256": sha(out), "music_bytes": len(out),
        "sounds_sha256": sha((dst / "audio.rpf/core.metadata.rpf/eea904bacae41bbe").read_bytes()),
        "banksizes_sha256": sha((dst / "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6").read_bytes()),
        "pack_sha256": sha((dst / "audio.rpf/sfx/core.radiostation.konchelga_fm.rpf").read_bytes()),
        "our_slots": OUR_SLOTS,
        "slots": slots,
        "pairs": pairs,
        "readback": "PASS",
    }
    rp = Path(a.report)
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("status", "readback", "music_sha256", "music_bytes")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
