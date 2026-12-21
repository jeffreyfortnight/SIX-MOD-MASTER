#!/usr/bin/env python3
"""Tolerant, normalization-aware identity + codec test for a candidate decoded table1 block.

Why this exists: names36.py assumes the in-memory names are already normalized
("core.script/cooking"). A candidate file (e.g. work/session84/table1.decoded.bin) may hold
the RAW stored form ("core.script\\Cooking") that the loader normalizes (lowercase + '\\'->'/')
before joaat, and may carry trailing zero padding after the last name. This tool:
  1) parses [count u32 offsets][strings] tolerantly (names extracted up to first NUL),
  2) cross-checks joaat(normalize(name_i)) against the runtime keys[] for EVERY name under
     several normalizations - the decisive identity test (4990/4990 => it IS the table),
  3) runs the known-plaintext codec probe (raw decoded bytes vs on-disk encoded payload).
READ-ONLY. Never writes game files / installs / runs the game. Full blocks stay in work/.

Usage:
  python table1_check.py --bin work/session84/table1.decoded.bin \
      --scan mods/konchelga_radio/evidence/run35/scan.json \
      --sounds work/session76/staging-v0.35.0/audio.rpf/core.metadata.rpf/eea904bacae41bbe \
      --out work/session84/table1_report.json
"""
from __future__ import annotations
import argparse, json, struct, hashlib
from pathlib import Path
import names36 as N

def norm_variants(s: str):
    return {"raw": s, "lower": s.lower(), "slash": s.replace("\\", "/"),
            "lower+slash": s.replace("\\", "/").lower()}

def parse_tolerant(dump: bytes, count: int):
    offs_len = count * 4
    if len(dump) <= offs_len: return None, None, ["dump shorter than offset array"]
    strings = dump[offs_len:]; slen = len(strings)
    offs = list(struct.unpack_from("<%dI" % count, dump, 0))
    errs = []
    if offs[0] != 0: errs.append("offsets[0]=%d (expected 0)" % offs[0])
    if any(offs[i] >= offs[i+1] for i in range(count-1)): errs.append("offsets not strictly increasing")
    names = []; nonprint = 0
    for i in range(count):
        start = offs[i]
        if start >= slen: names.append(None); errs.append("name %d offset out of range" % i); continue
        end = strings.find(b"\x00", start)
        if end < 0: end = slen
        body = strings[start:end]
        if any(not (0x20 <= b <= 0x7E) for b in body): nonprint += 1
        try: names.append(body.decode("ascii"))
        except Exception: names.append(None)
    last_end = offs[-1] + (len(names[-1]) + 1 if names[-1] is not None else 0)
    padding = slen - last_end
    return offs, names, {"errors": errs[:20], "nonprintable_names": nonprint,
                        "trailing_padding_bytes": padding, "strings_len": slen}

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", required=True); ap.add_argument("--scan")
    ap.add_argument("--sounds"); ap.add_argument("--count", type=int, default=N.COUNT)
    ap.add_argument("--disk-offset", type=int, default=N.DISK_OFFSET); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    bp = Path(a.bin)
    if not bp.is_file(): print("STOP: missing", bp); return 2
    dump = bp.read_bytes()
    offs, names, meta = parse_tolerant(dump, a.count)
    rep = {"schema": "table1-check/1", "bin": str(bp), "sha256": hashlib.sha256(dump).hexdigest(),
           "bytes": len(dump), "count": a.count, "structure": meta}
    if names:
        rep["first_name_raw"] = repr(names[0]); rep["last_name_raw"] = repr(names[-1])
        rep["sample_first5"] = names[:5]; rep["sample_last5"] = names[-5:]
    keys = None
    if a.scan and Path(a.scan).is_file():
        keys = N.find_keys(json.loads(Path(a.scan).read_text(encoding="utf-8")), a.count)
    if names and keys:
        cross = {}
        for label in ("raw", "lower", "slash", "lower+slash"):
            m = 0
            for nm, k in zip(names, keys):
                if nm is None: continue
                if N.joaat(norm_variants(nm)[label]) == k: m += 1
            cross[label] = {"matched": m, "of": a.count, "all_match": m == a.count}
        rep["keys_crosscheck_by_normalization"] = cross
        best = max(cross, key=lambda L: cross[L]["matched"])
        rep["best_normalization"] = best; rep["best_matched"] = cross[best]["matched"]
        rep["identity_confirmed"] = cross[best]["all_match"]
    else:
        rep["keys_crosscheck_by_normalization"] = "keys[] not available (need scan.json with keys array)"
        rep["identity_confirmed"] = False
    if a.sounds and names:
        sb = Path(a.sounds).read_bytes(); o = a.disk_offset
        ln = struct.unpack_from("<I", sb, o)[0]; ct = struct.unpack_from("<I", sb, o+4)[0]
        payload = sb[o+8: o+8+(ln-4)]
        cp = {"disk_len_field": ln, "disk_count_field": ct, "disk_payload_bytes": len(payload)}
        cp.update(N.codec_probe(dump, payload))
        rep["codec_probe"] = cp
    if rep.get("identity_confirmed"):
        rep["verdict"] = "CONFIRMED container-names table (raw form); normalization=%s gives %d/%d joaat==keys" % (
            rep["best_normalization"], rep["best_matched"], a.count)
    elif rep.get("best_matched", 0) >= int(0.99 * a.count):
        rep["verdict"] = "NEAR-CONFIRMED (%d/%d under %s); inspect the few mismatching names / tail padding before trusting" % (
            rep["best_matched"], a.count, rep["best_normalization"])
    elif rep.get("codec_probe", {}).get("repeating_xor") or rep.get("codec_probe", {}).get("constant_single_byte_xor"):
        rep["verdict"] = "codec reversible on this block - identity strongly supported; verify normalization tail/padding"
    else:
        rep["verdict"] = "NOT confirmed: low joaat match and no clean codec - likely wrong/partial decode or a different table"
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("identity_confirmed:", rep.get("identity_confirmed"), "| best:", rep.get("best_normalization"),
          rep.get("best_matched"), "/", a.count)
    print("verdict:", rep["verdict"])
    if "codec_probe" in rep: print("codec:", rep["codec_probe"].get("verdict"))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
