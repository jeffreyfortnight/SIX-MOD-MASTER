#!/usr/bin/env python3
"""Recovered table1 codec primitive (XTEA-like 6-round chained transform).

Algorithm recovered statically from game_scarlett_master.exe:
  * decoder RVA 0x5541720 (FUN_145541720)
  * called at RVA 0x1b4b475 from FUN_141b4b3d0
  * key pointer comes from callback (manager+0x48)(hash), hash 0xac9e7e35 / 0x5b3f458a / 0
  * initial sum 0xb54cda56, delta 0x61c88647, 6 rounds
  * key word index for word i: ((sum >> 2) ^ i) & 3; final word 0 uses (sum >> 2) & 3

The 128-bit key value is NOT recovered in this session. Functions below are generic;
supply the 4 key words to run the mandatory round-trip gate.
"""
from __future__ import annotations

import argparse
import hashlib
import struct
from pathlib import Path

MASK = 0xFFFFFFFF
DELTA = 0x61C88647
INITIAL_SUM = 0xB54CDA56
ROUNDS = 6
DISK_OFFSET = 9588019


def _f(key_word: int, v1: int, v6: int, s: int) -> int:
    t1 = ((key_word ^ v1) + (v6 ^ s)) & MASK
    t2 = (((v1 << 4) & MASK) ^ (v6 >> 3)) + (((v6 * 4) & MASK) ^ (v1 >> 5)) & MASK
    return (t1 ^ t2) & MASK


def decode_words(words: list[int], key: list[int]) -> list[int]:
    w = list(words)
    n = len(w)
    s = INITIAL_SUM
    v6 = w[0]
    for _ in range(ROUNDS):
        i = n - 1
        v4 = w[i]
        while i:
            v1 = w[i - 1]
            k = key[((s >> 2) ^ i) & 3]
            v6 = (v4 - _f(k, v1, v6, s)) & MASK
            w[i] = v6
            i -= 1
            v4 = v1
        v4 = w[n - 1]
        k = key[(s >> 2) & 3]
        v6 = (w[0] - _f(k, v4, v6, s)) & MASK
        w[0] = v6
        s = (s + DELTA) & MASK
    return w


def encode_words(words: list[int], key: list[int]) -> list[int]:
    w = list(words)
    n = len(w)
    sums = []
    s = INITIAL_SUM
    for _ in range(ROUNDS):
        sums.append(s)
        s = (s + DELTA) & MASK
    for s in reversed(sums):
        a = w
        b = [0] * n
        b[0] = (a[0] + _f(key[(s >> 2) & 3], a[n - 1], a[1], s)) & MASK
        for i in range(1, n - 1):
            b[i] = (a[i] + _f(key[((s >> 2) ^ i) & 3], b[i - 1], a[i + 1], s)) & MASK
        b[n - 1] = (a[n - 1] + _f(key[((s >> 2) ^ (n - 1)) & 3], b[n - 2], b[0], s)) & MASK
        w = b
    return w


def words_to_bytes(words: list[int]) -> bytes:
    return struct.pack("<%dI" % len(words), *words)


def bytes_to_words(data: bytes) -> list[int]:
    return list(struct.unpack("<%dI" % (len(data) // 4), data))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", required=True, help="decoded block (work/session84/table1.decoded.bin)")
    ap.add_argument("--sounds", required=True, help="sounds_common file")
    ap.add_argument("--key", required=True, help="4 hex u32 words, comma separated")
    ap.add_argument("--disk-offset", type=int, default=DISK_OFFSET)
    args = ap.parse_args()
    key = [int(x, 16) for x in args.key.split(",")]
    if len(key) != 4:
        raise SystemExit("key must be 4 comma-separated hex u32 words")
    decoded = Path(args.bin).read_bytes()
    sb = Path(args.sounds).read_bytes()
    o = args.disk_offset
    ln = struct.unpack_from("<I", sb, o)[0]
    encoded = sb[o + 8:o + 8 + (ln - 4)]
    if len(decoded) != len(encoded):
        raise SystemExit("length mismatch")
    dw = bytes_to_words(decoded)
    ew = bytes_to_words(encoded)
    dec_out = words_to_bytes(decode_words(ew, key))
    enc_out = words_to_bytes(encode_words(dw, key))
    ok_dec = hashlib.sha256(dec_out).hexdigest() == hashlib.sha256(decoded).hexdigest()
    ok_enc = hashlib.sha256(enc_out).hexdigest() == hashlib.sha256(encoded).hexdigest()
    print("decode(encoded)==decoded:", ok_dec, hashlib.sha256(dec_out).hexdigest())
    print("encode(decoded)==encoded:", ok_enc, hashlib.sha256(enc_out).hexdigest())
    return 0 if ok_dec and ok_enc else 1


if __name__ == "__main__":
    raise SystemExit(main())
