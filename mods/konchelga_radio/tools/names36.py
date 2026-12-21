#!/usr/bin/env python3
"""Offline analysis of the run 36 container-names dump (probe v0.26.1).

Validates konchelga_names.bin exactly like the probe's names_block_ok_with, cross-checks
joaat(name_i) against the runtime container keys[] (from radio80 scan.json when present),
and runs a first-pass KNOWN-PLAINTEXT codec probe against the on-disk encoded block in
sounds_common (decoded memory block XOR/compare encoded file block).

READ-ONLY. Never writes game files, never installs a mod, never runs the game. The full
names.bin is game-derived data and stays in work/ (not committed); only the JSON reports
produced here are evidence.

Usage:
  python names36.py --bin work/session84/konchelga_names.bin \
      --sounds work/session76/staging-v0.35.0/audio.rpf/core.metadata.rpf/eea904bacae41bbe \
      --scan work/session84/scan.json \
      --out-names work/session84/names_report.json --out-codec work/session84/codec_probe.json
"""
from __future__ import annotations
import argparse, json, math, struct, sys
from collections import Counter
from pathlib import Path

COUNT = 4990
DUMP_BYTES = 250744
DISK_OFFSET = 9588019          # u32 len; +4 u32 count; +8 encoded payload
FIRST_NAME = "core.script/cooking"

def joaat(s: str) -> int:
    h = 0
    for c in s.lower().encode("ascii"):
        h = (h + c) & 0xFFFFFFFF; h = (h + (h << 10)) & 0xFFFFFFFF; h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF; h ^= h >> 11; h = (h + (h << 15)) & 0xFFFFFFFF
    return h

def parse_names(dump: bytes, count: int):
    errs = []; offs_len = count * 4
    if len(dump) <= offs_len:
        return None, None, ["dump shorter than offset array"]
    strings = dump[offs_len:]; slen = len(strings)
    offs = list(struct.unpack_from("<%dI" % count, dump, 0))
    if offs[0] != 0: errs.append("offsets[0] != 0 (got %d)" % offs[0])
    names = []
    for i in range(count):
        start = offs[i]; end = offs[i + 1] if i + 1 < count else slen
        if start >= slen or end > slen or end <= start:
            errs.append("name %d bounds invalid (%d..%d of %d)" % (i, start, end, slen)); names.append(None); continue
        raw = strings[start:end]
        if raw[-1:] != b"\x00": errs.append("name %d not NUL-terminated" % i)
        body = raw[:-1]
        if b"\x00" in body: errs.append("name %d has interior NUL" % i)
        if not body or any(not (0x20 <= b <= 0x7E) for b in body):
            errs.append("name %d not printable ASCII" % i)
        if i + 1 < count and start + len(body) + 1 != offs[i + 1]:
            errs.append("name %d not contiguous with next" % i)
        try: names.append(body.decode("ascii"))
        except Exception: names.append(None)
    if any(offs[i] >= offs[i + 1] for i in range(count - 1)):
        errs.append("offsets not strictly increasing")
    if names and names[0] != FIRST_NAME:
        errs.append("first name != %r (got %r)" % (FIRST_NAME, names[0]))
    return offs, names, errs

def find_keys(obj, count):
    """Recursively locate a list of `count` integer hashes (the container keys[])."""
    if isinstance(obj, list):
        if len(obj) == count and all(isinstance(x, (int, str)) for x in obj):
            try:
                vals = [int(x, 16) if isinstance(x, str) else int(x) for x in obj]
                if all(0 <= v <= 0xFFFFFFFF for v in vals): return vals
            except Exception: pass
        for x in obj:
            r = find_keys(x, count)
            if r: return r
    elif isinstance(obj, dict):
        for v in obj.values():
            r = find_keys(v, count)
            if r: return r
    return None

def entropy(b: bytes) -> float:
    if not b: return 0.0
    n = len(b); return -sum((c / n) * math.log2(c / n) for c in Counter(b).values())

def codec_probe(decoded: bytes, encoded: bytes):
    out = {"length_match": len(decoded) == len(encoded), "decoded_bytes": len(decoded),
           "encoded_bytes": len(encoded), "encoded_entropy": round(entropy(encoded), 4)}
    if len(decoded) != len(encoded):
        out["verdict"] = "length mismatch - not a length-preserving byte cipher"; return out
    n = len(decoded)
    K = bytes(a ^ b for a, b in zip(decoded, encoded))
    out["xor_keystream_entropy"] = round(entropy(K), 4)
    out["xor_keystream_head32"] = K[:32].hex()
    uniq = set(K)
    out["constant_single_byte_xor"] = (len(uniq) == 1)
    if len(uniq) == 1:
        out["xor_key_byte"] = "0x%02x" % K[0]
    sample = min(8192, n); best = None
    cands = list(range(1, 257)) + [512, 1024, 2048, 4096, 8192, 16384, 32768, 65536]
    for p in cands:
        if p >= n: continue
        match = sum(1 for i in range(sample) if K[i] == K[i % p])
        if match / sample > 0.999:
            full = sum(1 for i in range(n) if K[i] == K[i % p]) / n
            if full > 0.9999:
                best = {"period": p, "full_match_ratio": round(full, 6), "key_hex": K[:p].hex()}; break
    out["repeating_xor"] = best
    fwd = {}; consistent = True
    for a, b in zip(decoded, encoded):
        if a in fwd and fwd[a] != b: consistent = False; break
        fwd[a] = b
    out["monoalphabetic_substitution_consistent"] = consistent
    out["substitution_distinct_pairs"] = len(fwd)
    out["chain_xor_plain_prev_ratio"] = round(sum(1 for i in range(1, n) if encoded[i] == (decoded[i] ^ decoded[i-1])) / (n-1), 4)
    out["chain_xor_cipher_prev_ratio"] = round(sum(1 for i in range(1, n) if encoded[i] == (decoded[i] ^ encoded[i-1])) / (n-1), 4)
    if out["constant_single_byte_xor"]:
        v = "single-byte XOR (key 0x%02x) - trivially reversible" % K[0]
    elif best:
        v = "repeating-XOR key recovered, period %d, full-block verified - reversible for v0.37.0" % best["period"]
    elif consistent:
        v = "monoalphabetic byte substitution - reversible via the 256-byte map"
    elif out["xor_keystream_entropy"] > 7.99 and not best:
        v = "stream-cipher/PRNG-like keystream (no short period, near-uniform) - needs key recovery or Ghidra RE of the decoder"
    else:
        v = "structured transform, no short XOR period - inspect keystream head and position dependence; Ghidra RE recommended"
    out["verdict"] = v
    return out

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", required=True); ap.add_argument("--sounds")
    ap.add_argument("--scan"); ap.add_argument("--count", type=int, default=COUNT)
    ap.add_argument("--disk-offset", type=int, default=DISK_OFFSET)
    ap.add_argument("--out-names", required=True); ap.add_argument("--out-codec")
    a = ap.parse_args()
    bp = Path(a.bin)
    if not bp.is_file():
        print("STOP: names.bin missing: %s (probe likely logged names: not_found)" % bp); return 2
    dump = bp.read_bytes()
    offs, names, errs = parse_names(dump, a.count)
    import hashlib
    rep = {"schema": "names36/1", "bin": str(bp), "sha256": hashlib.sha256(dump).hexdigest(),
           "bytes": len(dump), "expected_bytes": DUMP_BYTES if a.count == COUNT else None,
           "count": a.count, "valid": not errs, "errors": errs[:40]}
    if names:
        good = [x for x in names if x]
        rep["first_name"] = names[0]; rep["last_name"] = names[-1]
        rep["printable_names"] = len(good)
        rep["sample_first20"] = names[:20]; rep["sample_last20"] = names[-20:]
        hashes = [joaat(x) if x else None for x in names]
        rep["joaat_first"] = "0x%08x" % hashes[0] if hashes[0] is not None else None
        rep["joaat_last"] = "0x%08x" % hashes[-1] if hashes[-1] is not None else None
        if a.scan and Path(a.scan).is_file():
            keys = find_keys(json.loads(Path(a.scan).read_text(encoding="utf-8")), a.count)
            if keys:
                match = sum(1 for h, k in zip(hashes, keys) if h == k)
                rep["keys_crosscheck"] = {"matched": match, "of": a.count,
                    "keys_first": "0x%08x" % keys[0], "all_match": match == a.count}
            else:
                rep["keys_crosscheck"] = "keys[] array of length %d not found in scan.json" % a.count
    Path(a.out_names).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out_names).write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("names valid:", rep["valid"], "| bytes:", len(dump), "| errors:", len(errs))
    if errs: print("first errors:", errs[:5])
    if a.sounds and a.out_codec and names and not errs:
        sb = Path(a.sounds).read_bytes(); o = a.disk_offset
        ln = struct.unpack_from("<I", sb, o)[0]; ct = struct.unpack_from("<I", sb, o + 4)[0]
        payload = sb[o + 8: o + 8 + (ln - 4)]
        cp = {"disk_len_field": ln, "disk_count_field": ct, "disk_payload_bytes": len(payload),
              "count_matches": ct == a.count, "payload_matches_dump_len": len(payload) == len(dump)}
        cp.update(codec_probe(dump, payload))
        Path(a.out_codec).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out_codec).write_text(json.dumps(cp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("codec verdict:", cp.get("verdict"))
    return 0 if not errs else 1

if __name__ == "__main__":
    raise SystemExit(main())
