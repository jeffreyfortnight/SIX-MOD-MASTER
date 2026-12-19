#!/usr/bin/env python3
"""Build v0.27.0 on top of v0.25.0 staging (session 62, run 21): isolate FORM of our chain vs OUR AWC bytes.

  TL entry 0 (row 98219): OUR class-15 0x29C9079D -> our class-8 0x852BF263 (duration -> 169591 ms)
     -> our leaf 0x3A80D69F patched to point at the STOCK good_4_u bank:
        container = 0x819ECF49 = joaat('core.radiostation.flash_fm/good_4_u'),
        wave      = 0x4FA36BB9 = joaat('good_4_u');
     RTT_852BF263 key -> 0x1B65 (stock good_4_u trackid 7013), RTB_852BF263 -> stock good_4_u beat grid.
  TL entry 1 (row 98220 -> 9437): stock class-15 0x3FDE28E0 (known audible in run 20) - control.
Everything else byte-identical to v0.25.0; our AWC/pack/BankSizes stay installed but unused by entry 0.
"""
from __future__ import annotations
import argparse, hashlib, json, shutil, struct, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; MOD = HERE.parent; REPO = MOD.parents[1]
sys.path.insert(0, str(HERE))
import native_author as na

MUSIC_ENTRY = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
SOUNDS_ENTRY = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
TL_HASH = 0x0F1BFFD1
ROW_OUR_TRACK = 98219
ROW_CONTROL = 9437
CLASS8 = 0x852BF263
LEAF = 0x3A80D69F
RTT = 0xA0DB2C35
RTB = 0x6AF066F7
NEW_DURATION_MS = 169591
STOCK_CONTAINER = 0x819ECF49
STOCK_WAVE = 0x4FA36BB9
STOCK_TITLE_ID = 0x1B65
STOCK_BEATS = [(1705, 32), (24425, 80), (53341, 32), (76063, 112), (116532, 16), (128110, 113), (168954, 2)]

def sha(b): return hashlib.sha256(b).hexdigest()

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(REPO / "work/konchelga-native/staging-v0.25.0"))
    ap.add_argument("--dst", default=str(REPO / "work/konchelga-native/staging-v0.27.0"))
    ap.add_argument("--report", default=str(MOD / "evidence/build-v0270.json"))
    a = ap.parse_args()
    src, dst = Path(a.src), Path(a.dst)
    if dst.exists(): shutil.rmtree(dst)
    shutil.copytree(src, dst)

    # --- sounds: class-8 duration, leaf -> stock bank
    sp = dst / SOUNDS_ENTRY; sraw = bytearray(sp.read_bytes())
    sm = na.Meta(bytes(sraw), "sounds")
    o8 = sm.objects[sm.by_hash[CLASS8]]; ol = sm.objects[sm.by_hash[LEAF]]
    assert o8.cls == 8 and o8.size == 25 and ol.cls == 12 and ol.size == 21
    old_dur = struct.unpack_from("<I", sraw, 8 + o8.off + 0x0F)[0]
    struct.pack_into("<I", sraw, 8 + o8.off + 0x0F, NEW_DURATION_MS)
    old_cont = struct.unpack_from("<I", sraw, 8 + ol.off + 2)[0]
    old_wave = struct.unpack_from("<I", sraw, 8 + ol.off + 6)[0]
    struct.pack_into("<I", sraw, 8 + ol.off + 2, STOCK_CONTAINER)
    struct.pack_into("<I", sraw, 8 + ol.off + 6, STOCK_WAVE)
    sp.write_bytes(bytes(sraw))

    # --- music: TL entry 1 -> stock row; RTT key; RTB grid
    mp = dst / MUSIC_ENTRY; mraw = bytearray(mp.read_bytes())
    mm = na.Meta(bytes(mraw), "music")
    tl = mm.objects[mm.by_hash[TL_HASH]]
    assert tl.cls == 17 and tl.size == 200 and mraw[8 + tl.off + 1] == 0x04
    rows = [struct.unpack_from("<I", mraw, 8 + tl.off + 0x4C + 4 * i)[0] for i in range(2)]
    assert rows == [ROW_OUR_TRACK, 98220], rows
    assert mm.ext[ROW_OUR_TRACK][0] == 0x29C9079D and mm.ext[ROW_CONTROL][0] == 0x3FDE28E0
    struct.pack_into("<I", mraw, 8 + tl.off + 0x4C + 4 * 1, ROW_CONTROL)
    ro = mm.objects[mm.by_hash[RTT]]; rb = mm.objects[mm.by_hash[RTB]]
    assert ro.cls == 19 and ro.size == 20 and rb.cls == 19 and rb.size == 68
    assert struct.unpack_from("<II", mraw, 8 + ro.off + 12) == (0, 0x3EB)
    struct.pack_into("<I", mraw, 8 + ro.off + 16, STOCK_TITLE_ID)
    for i, (pos, flag) in enumerate(STOCK_BEATS):
        struct.pack_into("<II", mraw, 8 + rb.off + 12 + 8 * i, pos, flag)
    mp.write_bytes(bytes(mraw))

    man_p = dst / "vicerpf-mod.json"; man = json.loads(man_p.read_text(encoding="utf-8"))
    man["version"] = "0.27.0"
    man["description"] = ("POSHLAYA MOLLY v0.27.0 (session 62, run 21): isolation of chain FORM vs our AWC bytes. "
        "TL entry 0 = our class-15/class-8/leaf, but leaf -> STOCK good_4_u bank (container 0x819ECF49, wave 0x4FA36BB9, "
        "duration 169591 ms, RTT key 0x1B65, RTB = good_4_u beats); TL entry 1 = stock class-15 row 9437 (control).")
    man_p.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    rep = {"schema": "build-v0270/1", "session": 62,
           "status": "v0.27.0 built: entry0 = our chain -> stock good_4_u bank; entry1 = stock row 9437 (control)",
           "music_sha256": sha(bytes(mraw)), "sounds_sha256": sha(bytes(sraw)),
           "tl_rows": [ROW_OUR_TRACK, ROW_CONTROL], "class8_duration": [old_dur, NEW_DURATION_MS],
           "leaf": {"container": [hex(old_cont), hex(STOCK_CONTAINER)], "wave": [hex(old_wave), hex(STOCK_WAVE)]},
           "rtt_key": ["0x3eb", hex(STOCK_TITLE_ID)], "rtb_beats": STOCK_BEATS,
           "dst": str(dst)}
    Path(a.report).write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1)); return 0

if __name__ == "__main__":
    raise SystemExit(main())
