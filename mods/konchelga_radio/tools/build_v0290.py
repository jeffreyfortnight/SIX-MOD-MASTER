#!/usr/bin/env python3
"""v0.29.0 = v0.28.0 + возврат НАШЕЙ цепочки на НАШ банк (сессия 66, задача E).

Подготовить staging, НЕ устанавливать (установка — только после прогона 23/24).

Изменения относительно v0.28.0 (все — обратно к значениям v0.25.0, т.е. к нашему банку):
  sounds (eea904ba...):
    class-8 0x852BF263: duration 169591 -> 196341 мс (наш AWC 196.341 с; +0x0F..+0x12)
                        +0x15..+0x18 остаётся 198193 -> sref[198193] = (0x3A80D69F, 2) наш leaf
    leaf 0x3A80D69F:    container 0x819ECF49 -> 0xCD340973 = joaat('core.radiostation.konchelga_fm/budu_tvoim_pesikom')
                        wave      0x4FA36BB9 -> 0xD7082B91 = joaat('budu_tvoim_pesikom')
                        строки 177187/177188 не меняются (общие class-17 определения)
  music (721304c4...):
    RTT 0xA0DB2C35:     key 0x1B65 -> 0x03EB (наш title id, как в v0.25.0)
    RTB 0x6AF066F7:     68 байт -> наша сетка из v0.25.0 (как в v0.25.0)
    class-12 0x7D90A808/0x3AB8B6E1: сентинел FFx16 ОСТАЁТСЯ (из v0.28.0)
    TL, class-15, class-12, artist, станция, class-14, пак — без изменений.
"""
from __future__ import annotations
import argparse, hashlib, json, shutil, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; MOD = HERE.parent; REPO = MOD.parents[1]
sys.path.insert(0, str(HERE)); import native_author as na

MUSIC_ENTRY = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
SOUNDS_ENTRY = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
CLASS8 = 0x852BF263
LEAF = 0x3A80D69F
RTT = 0xA0DB2C35
RTB = 0x6AF066F7
DURATION_MS = 196341
CONTAINER = 0xCD340973
WAVE = 0xD7082B91
RTT_KEY = 0x3EB
SREF_ROW_EXPECT = 198193


def sha(b): return hashlib.sha256(b).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(REPO / "work/konchelga-native/staging-v0.28.0"))
    ap.add_argument("--ref", default=str(REPO / "work/konchelga-native/staging-v0.25.0"))
    ap.add_argument("--dst", default=str(REPO / "work/konchelga-native/staging-v0.29.0"))
    ap.add_argument("--report", default=str(MOD / "evidence/build-v0290.json"))
    a = ap.parse_args()
    src, ref, dst = Path(a.src), Path(a.ref), Path(a.dst)
    if dst.exists(): shutil.rmtree(dst)
    shutil.copytree(src, dst)

    # --- reference values from v0.25.0
    rs = na.Meta.load(ref / SOUNDS_ENTRY)
    rm = na.Meta.load(ref / MUSIC_ENTRY)
    r8 = rs.objects[rs.by_hash[CLASS8]]; rleaf = rs.objects[rs.by_hash[LEAF]]
    r8b = rs.obj_bytes(r8); rleafb = rs.obj_bytes(rleaf)
    ref_dur = struct.unpack_from("<I", r8b, 0x0F)[0]
    ref_cont, ref_wave = struct.unpack_from("<II", rleafb, 2)
    ref_rtb = rm.obj_bytes(rm.objects[rm.by_hash[RTB]])
    ref_rtt_key = struct.unpack_from("<I", rm.obj_bytes(rm.objects[rm.by_hash[RTT]]), 16)[0]
    if ref_dur != DURATION_MS: raise na.NativeError(f"ref duration {ref_dur} != {DURATION_MS}")
    if (ref_cont, ref_wave) != (CONTAINER, WAVE): raise na.NativeError(f"ref leaf {ref_cont:#x}/{ref_wave:#x} unexpected")
    if ref_rtt_key != RTT_KEY: raise na.NativeError(f"ref rtt key {ref_rtt_key:#x} != {RTT_KEY:#x}")

    # --- sounds
    sp = dst / SOUNDS_ENTRY; sraw = bytearray(sp.read_bytes())
    sm = na.Meta(bytes(sraw), "v0.28.0-sounds")
    o8 = sm.objects[sm.by_hash[CLASS8]]; ol = sm.objects[sm.by_hash[LEAF]]
    if o8.cls != 8 or o8.size != 25 or ol.cls != 12 or ol.size != 21: raise na.NativeError("shape")
    if struct.unpack_from("<I", sraw, 8 + o8.off + 0x15)[0] != SREF_ROW_EXPECT: raise na.NativeError("sref row changed")
    struct.pack_into("<I", sraw, 8 + o8.off + 0x0F, DURATION_MS)
    struct.pack_into("<II", sraw, 8 + ol.off + 2, CONTAINER, WAVE)
    sdiff = sum(1 for i in range(len(sraw)) if sraw[i] != sm.raw[i])
    if sdiff != 10: raise na.NativeError(f"sounds: expected 10 changed bytes, got {sdiff}")
    after_s = na.Meta(bytes(sraw), "v0.29.0-sounds")
    if after_s.ext != sm.ext or after_s.index != sm.index or after_s.tables != sm.tables:
        raise na.NativeError("sounds: external tables/index changed")
    # read-back: class-8 -> sref row -> our leaf -> our container/wave
    _, rows = na.sound_ref_table(after_s)
    row = struct.unpack_from("<I", after_s.obj_bytes(after_s.objects[after_s.by_hash[CLASS8]]), 0x15)[0]
    rh, rk = rows[row]
    if row != SREF_ROW_EXPECT or rh != LEAF or rk != 2: raise na.NativeError(f"read-back sref {row} -> {rh:#x}/{rk}")
    lb = after_s.obj_bytes(after_s.objects[after_s.by_hash[LEAF]])
    if struct.unpack_from("<II", lb, 2) != (CONTAINER, WAVE): raise na.NativeError("read-back leaf")
    if struct.unpack_from("<II", lb, 13) != (177187, 177188): raise na.NativeError("read-back leaf rows")
    sp.write_bytes(bytes(sraw))

    # --- music
    mp = dst / MUSIC_ENTRY; mraw = bytearray(mp.read_bytes())
    mm = na.Meta(bytes(mraw), "v0.28.0-music")
    ro = mm.objects[mm.by_hash[RTT]]; rb = mm.objects[mm.by_hash[RTB]]
    if ro.cls != 19 or ro.size != 20 or rb.cls != 19 or rb.size != 68: raise na.NativeError("class19 shape")
    cur_rtb = mm.obj_bytes(rb)
    cur_key = struct.unpack_from("<I", mm.obj_bytes(ro), 16)[0]
    exp_m = (sum(1 for i in range(68) if cur_rtb[i] != ref_rtb[i])
             + sum(1 for a, b in zip(struct.pack("<I", cur_key), struct.pack("<I", RTT_KEY)) if a != b))
    struct.pack_into("<I", mraw, 8 + ro.off + 16, RTT_KEY)
    mraw[8 + rb.off:8 + rb.off + 68] = ref_rtb
    mdiff = sum(1 for i in range(len(mraw)) if mraw[i] != mm.raw[i])
    if mdiff != exp_m: raise na.NativeError(f"music: expected {exp_m} changed bytes, got {mdiff}")
    after_m = na.Meta(bytes(mraw), "v0.29.0-music")
    if after_m.ext != mm.ext or after_m.ext_rel != mm.ext_rel or after_m.index != mm.index or after_m.tables != mm.tables:
        raise na.NativeError("music: external tables/index changed")
    # sentinel FF still in both title objects; TL unchanged
    for h in (0x7D90A808, 0x3AB8B6E1):
        if after_m.obj_bytes(after_m.objects[after_m.by_hash[h]])[0x50:0x60] != b"\xff" * 16:
            raise na.NativeError(f"sentinel lost {h:#x}")
    if struct.unpack_from("<I", after_m.obj_bytes(after_m.objects[after_m.by_hash[RTT]]), 16)[0] != RTT_KEY:
        raise na.NativeError("read-back rtt key")
    if after_m.obj_bytes(after_m.objects[after_m.by_hash[RTB]]) != ref_rtb: raise na.NativeError("read-back rtb")
    mp.write_bytes(bytes(mraw))

    man_p = dst / "vicerpf-mod.json"; man = json.loads(man_p.read_text(encoding="utf-8"))
    man["version"] = "0.29.0"
    man["description"] = ("POSHLAYA MOLLY v0.29.0 (session 66, task E; NOT installed): v0.28.0 + our chain back to OUR bank. "
        "sounds: class-8 0x852BF263 duration 196341 ms, leaf 0x3A80D69F container 0xCD340973 / wave 0xD7082B91; "
        "music: RTT_852BF263 key 0x03EB, RTB_852BF263 = our grid; class-12 sentinel FFx16 kept; entry1 stock row 9437 kept.")
    man_p.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    rep = {"schema": "build-v0290/1", "session": 66,
           "status": "v0.29.0 staging built (NOT installed): v0.28.0 + our chain -> our bank",
           "music_sha256": sha(bytes(mraw)), "sounds_sha256": sha(bytes(sraw)),
           "sounds_changed_bytes": sdiff, "music_changed_bytes": mdiff,
           "class8_duration": [169591, DURATION_MS], "leaf_container_wave": [[hex(0x819ECF49), hex(0x4FA36BB9)], [hex(CONTAINER), hex(WAVE)]],
           "sref_row": row, "sref_target": [f"{rh:08x}", rk], "rtt_key": [hex(0x1B65), hex(RTT_KEY)],
           "rtb_restored_from": str(ref), "dst": str(dst), "installed": False}
    Path(a.report).write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
