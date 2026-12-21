#!/usr/bin/env python3
"""Cheap offline known-plaintext attack on the table1 stream codec (before Ghidra).

We have the full decoded block (work/session84/table1.decoded.bin) and the on-disk encoded
payload, so K = decoded XOR encoded is the full keystream. This tries to identify its generator:
RC4 with candidate keys, common PRNGs (LCG/xorshift32/MT19937) with candidate seeds, and
structural checks. READ-ONLY. If a generator reproduces K byte-for-byte, the codec is recovered
and can be extended to the longer v0.37.0 block. If nothing matches, go to Ghidra RE.

Usage:
  python codec_attack.py --bin work/session84/table1.decoded.bin \
      --sounds work/session76/staging-v0.35.0/audio.rpf/core.metadata.rpf/eea904bacae41bbe \
      --out work/session84/codec_attack.json
"""
from __future__ import annotations
import argparse, json, struct, random, hashlib
from pathlib import Path

DISK_OFFSET = 9588019

def rc4_keystream(key: bytes, n: int) -> bytes:
    S = list(range(256)); j = 0
    for i in range(256):
        j = (j + S[i] + key[i % len(key)]) & 0xFF; S[i], S[j] = S[j], S[i]
    out = bytearray(); i = j = 0
    for _ in range(n):
        i = (i + 1) & 0xFF; j = (j + S[i]) & 0xFF; S[i], S[j] = S[j], S[i]
        out.append(S[(S[i] + S[j]) & 0xFF])
    return bytes(out)

def lcg_bytes(a, c, seed, n, shift):
    s = seed & 0xFFFFFFFF; out = bytearray()
    for _ in range(n):
        s = (a * s + c) & 0xFFFFFFFF; out.append((s >> shift) & 0xFF)
    return bytes(out)

def xorshift32_bytes(seed, n):
    s = seed & 0xFFFFFFFF or 1; out = bytearray()
    for _ in range(n):
        s ^= (s << 13) & 0xFFFFFFFF; s ^= s >> 17; s ^= (s << 5) & 0xFFFFFFFF
        out.append(s & 0xFF)
    return bytes(out)

def mt_bytes(seed, n):
    r = random.Random(seed); return bytes(r.getrandbits(8) for _ in range(n))

def candidate_keys():
    strs = [b"sounds_common", b"core.metadata", b"sounds", b"metadata", b"RAGE", b"rage",
            b"audRadioStation", b"konchelga", b"konchelga_fm", b"flash_fm", b"core.radiostation.flash_fm",
            b"core.script/cooking", b"core.script\\Cooking", b"audio", b"audio.rpf", b"radiostation",
            b"poshlaya_molly", b"POSHLAYA MOLLY", b"v0.35.0", b"table1", b"preindex", b"core"]
    keys = list(strs)
    for h in (0x4309e344, 0xEC536D31, 0xFDE2C994, 0x819ECF49, 0xB28A65E1, 0x137E):
        keys += [struct.pack("<I", h), struct.pack(">I", h), ("%08x" % h).encode(), ("0x%08x" % h).encode()]
    for v in (250748, 250744, 250794, 4990, 4991, 230784, 19960):
        keys += [struct.pack("<I", v), struct.pack("<Q", v), str(v).encode()]
    keys += [bytes([b]) for b in range(256)]
    seen = set(); uniq = []
    for k in keys:
        if k not in seen: seen.add(k); uniq.append(k)
    return uniq

def candidate_seeds():
    return [0, 1, 2, 12345, 0x12345678, 250748, 250744, 4990, 4991, 230784, 19960,
            0x4309e344, 0xEC536D31, 0xFDE2C994, 0x137E, 0x65726f63]

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", required=True); ap.add_argument("--sounds", required=True)
    ap.add_argument("--disk-offset", type=int, default=DISK_OFFSET); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    dec = Path(a.bin).read_bytes(); sb = Path(a.sounds).read_bytes(); o = a.disk_offset
    ln = struct.unpack_from("<I", sb, o)[0]; enc = sb[o+8: o+8+(ln-4)]
    rep = {"decoded_bytes": len(dec), "encoded_bytes": len(enc)}
    if len(dec) != len(enc):
        rep["verdict"] = "length mismatch"; Path(a.out).write_text(json.dumps(rep, indent=2)+"\n"); return 2
    n = len(dec); K = bytes(x ^ y for x, y in zip(dec, enc)); head = K[:64]
    rep["keystream_head64"] = head.hex(); rep["keystream_sha256"] = hashlib.sha256(K).hexdigest()
    found = None
    for key in candidate_keys():
        if rc4_keystream(key, 64) == head and rc4_keystream(key, n) == K:
            found = {"cipher": "RC4", "key_repr": repr(key), "key_hex": key.hex()}; break
    rep["rc4_match"] = found
    if not found:
        prng = None
        for seed in candidate_seeds():
            for (aa, cc) in [(1664525, 1013904223), (214013, 2531011), (1103515245, 12345), (22695477, 1)]:
                for shift in (0, 8, 16, 24):
                    if lcg_bytes(aa, cc, seed, 64, shift) == head and lcg_bytes(aa, cc, seed, n, shift) == K:
                        prng = {"prng": "LCG", "a": aa, "c": cc, "seed": seed, "shift": shift}; break
                if prng: break
            if prng: break
            if xorshift32_bytes(seed, 64) == head and xorshift32_bytes(seed, n) == K:
                prng = {"prng": "xorshift32", "seed": seed}; break
            if mt_bytes(seed, 64) == head and mt_bytes(seed, n) == K:
                prng = {"prng": "MT19937", "seed": seed}; break
        rep["prng_match"] = prng; found = prng
    hints = {}
    for lag in (256, 512, 1024, 4096, 16384, 65536):
        if lag < n:
            hints["autocorr_lag_%d" % lag] = round(sum(1 for i in range(n-lag) if K[i]==K[i+lag])/(n-lag), 4)
    rep["structure_hints"] = hints
    rep["verdict"] = ("RECOVERED: %s - reproduce full keystream and extend for v0.37.0" % found) if found else \
        "no RC4/PRNG candidate matched - codec is custom; proceed to Ghidra RE of the stream reader/decoder"
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print("verdict:", rep["verdict"])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
