#!/usr/bin/env python3
"""tools/bank_ref_check.py - bank addressing audit for our station (offline, read-only).

  python tools/bank_ref_check.py --awc mods/konchelga_radio/assets/audio/budu_tvoim_pesikom.awc \
      --pack konchelga_fm --sounds <staging sounds blob> --banksizes <staging BankSizes blob> \
      --music <staging music blob> [--json out.json]
"""
import argparse, json, struct, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "mods/konchelga_radio/tools"))
import native_author as na

def find_u32(blob, val):
    pat, at = struct.pack("<I", val), 0
    while True:
        i = blob.find(pat, at)
        if i < 0: return
        yield i
        at = i + 1

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--awc", type=Path, required=True)
    ap.add_argument("--pack", required=True)
    ap.add_argument("--sounds", type=Path, required=True)
    ap.add_argument("--banksizes", type=Path, required=True)
    ap.add_argument("--music", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    raw = a.awc.read_bytes(); bank = a.awc.stem
    sounds = a.sounds.read_bytes(); bs = a.banksizes.read_bytes()
    out = {"awc": a.awc.name, "bytes": len(raw), "pack": a.pack, "bank": bank}
    # AWC header stream word (our layout: ADAT, flags, n, end, [tags], [extra], stream words)
    flags, n, end = struct.unpack_from("<III", raw, 4)
    at = 0x10
    if flags & 0x10000: at += 2 * n
    if flags & 0x200000: at += 4 * (n + 1)
    words = struct.unpack_from(f"<{n}I", raw, 0x24)
    out["awc_flags"] = f"0x{flags:08X}"
    out["awc_stream_words"] = [f"0x{w:08X}" for w in words]
    cid = words[0] & 0x1FFFFFFF
    out["awc_cid"] = f"0x{cid:08X}"
    j_bank = na.joaat(bank)
    out["joaat_bank"] = f"0x{j_bank:08X}"
    out["cid_eq_joaat_bank_low29"] = (cid == (j_bank & 0x1FFFFFFF))
    # leaf: class-12 object for sound <pack>_sound_<bank>__wave
    leaf_hash = na.joaat(f"{a.pack}_sound_{bank}__wave")
    sm = na.Meta(sounds, "sounds")
    out["leaf_hash"] = f"0x{leaf_hash:08X}"
    leaf = sm.obj_bytes(sm.objects[sm.by_hash[leaf_hash]]) if leaf_hash in sm.by_hash else None
    if leaf:
        cont = struct.unpack_from("<I", leaf, 2)[0]
        wave = struct.unpack_from("<I", leaf, 6)[0]
        out["leaf"] = {"size": len(leaf), "container": f"0x{cont:08X}", "wave": f"0x{wave:08X}",
                       "wave_eq_joaat_bank": wave == j_bank,
                       "container_str": f"core.radiostation.{a.pack}/{bank}",
                       "container_eq_joaat_convention": cont == na.joaat(f"core.radiostation.{a.pack}/{bank}")}
    else:
        out["leaf"] = None
    # class-8 streaming object: <pack>_sound_<bank>
    snd_hash = na.joaat(f"{a.pack}_sound_{bank}")
    out["sound_hash"] = f"0x{snd_hash:08X}"
    snd = sm.obj_bytes(sm.objects[sm.by_hash[snd_hash]]) if snd_hash in sm.by_hash else None
    if snd:
        dur = struct.unpack_from("<I", snd, 0x0F)[0]
        out["class8"] = {"size": len(snd), "duration_ms": dur, "bytes_hex": snd.hex(),
                         "marker_0c01": snd[0x13:0x15].hex(), "sref_byte_15": snd[0x15]}
    else:
        out["class8"] = None
    # BankSizes record by container hash
    if out.get("leaf"):
        cont = int(out["leaf"]["container"], 16)
        hits = list(find_u32(bs, cont))[:4]
        recs = []
        for off in hits:
            ctx = struct.unpack_from("<8I", bs, off)
            recs.append({"off": f"0x{off:X}", "u32": [f"0x{v:08X}" for v in ctx],
                         "size_match": len(raw) in ctx[1:3], "size": ctx[1], "group": f"0x{ctx[4]:08X}", "kind": ctx[5]})
        out["banksizes"] = recs
    # TL -> class-15 track rows -> sound refs
    if a.music:
        mm = na.Meta(a.music.read_bytes(), "music")
        tl = mm.obj_bytes(mm.objects[mm.by_hash[0x0F1BFFD1]])
        cnt = struct.unpack_from("<I", tl, 0x48)[0]
        tracks = []
        for i in range(cnt):
            row = struct.unpack_from("<I", tl, 0x4C + 4 * i)[0]
            h, k = mm.ext[row]
            o = mm.objects[mm.by_hash[h]] if h in mm.by_hash else None
            tb = mm.obj_bytes(o) if o else b""
            refs = []
            if o:
                for f in (0x0C, 0x10):
                    r = struct.unpack_from("<I", tb, f)[0]
                    eh, ek = mm.ext[r]
                    eo = mm.objects[mm.by_hash[eh]] if eh in mm.by_hash else None
                    refs.append({"field": hex(f), "row": r, "hash": f"0x{eh:08X}", "kind": ek,
                                 "class": eo.cls if eo else None, "size": eo.size if eo else None})
            tracks.append({"entry": i, "row": row, "hash": f"0x{h:08X}", "class": o.cls if o else None,
                           "bytes_hex": tb.hex(), "refs": refs})
        out["tl"] = {"byte1": f"0x{tl[1]:02X}", "count": cnt, "tracks": tracks}
    text = json.dumps(out, indent=1, ensure_ascii=False)
    if a.json: a.json.write_text(text, encoding="utf-8")
    print(text)

if __name__ == "__main__":
    main()
