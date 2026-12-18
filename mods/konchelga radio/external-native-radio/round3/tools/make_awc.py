#!/usr/bin/env python3
"""Build a new streamed (music) AWC bank from our own Ogg Opus file.

The result mirrors the layout of the game's radio-song banks:
  ADAT header (flags 0xFF250001, stream 0 = music stream, stream 1 = its channel id),
  tag 0xA3 (first unit of every 512 KiB block), tag 0x48 (music header),
  tag 0x55 (blocks of 0x80000 bytes, each one 24-byte channel record + page table + 2 KiB pages).
Only the audio of the given Ogg Opus file is used; no game audio is read or copied.

Standard library only. Output is deterministic for the same input file and stream name.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

MASK29 = 0x1FFFFFFF
PAGE = 0x800
BLOCK = 0x80000
FLAGS = 0xFF250001
PRE_SKIP = 312
CODEC_OPUS = 11


def joaat(text: str) -> int:
    h = 0
    for b in text.encode("utf-8"):
        h = (h + (b | 0x20 if 65 <= b <= 90 else b)) & 0xFFFFFFFF
        h = (h + ((h << 10) & 0xFFFFFFFF)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + ((h << 3) & 0xFFFFFFFF)) & 0xFFFFFFFF
    h ^= h >> 11
    return (h + ((h << 15) & 0xFFFFFFFF)) & 0xFFFFFFFF


def stream_id(name: str) -> int:
    return joaat(name) & MASK29


def parse_ogg(raw: bytes) -> tuple[int, int, list[bytes], int]:
    """Return (channels, pre_skip, audio packets, last granule) of one Ogg Opus stream."""
    if raw[:4] != b"OggS":
        raise ValueError("not an Ogg file")
    packets: list[bytes] = []
    cur = bytearray()
    end_granule = 0
    serial = None
    pos = 0
    n = len(raw)
    while pos + 27 <= n:
        if raw[pos:pos + 4] != b"OggS":
            raise ValueError(f"lost Ogg sync at 0x{pos:x}")
        ver = raw[pos + 4]
        if ver != 0:
            raise ValueError("unsupported Ogg version")
        granule = struct.unpack_from("<q", raw, pos + 6)[0]
        page_serial = struct.unpack_from("<I", raw, pos + 14)[0]
        nseg = raw[pos + 26]
        segs = raw[pos + 27:pos + 27 + nseg]
        body = pos + 27 + nseg
        if serial is None:
            serial = page_serial
        elif page_serial != serial:
            raise ValueError("chained or multiplexed Ogg streams are not supported")
        if granule >= 0:
            end_granule = granule
        at = body
        for seg in segs:
            cur.extend(raw[at:at + seg])
            at += seg
            if seg < 255:
                packets.append(bytes(cur))
                cur = bytearray()
        pos = at
    if cur:
        raise ValueError("truncated Ogg packet")
    if len(packets) < 3 or not packets[0].startswith(b"OpusHead") or not packets[1].startswith(b"OpusTags"):
        raise ValueError("not an Ogg Opus file (missing OpusHead/OpusTags/audio packets)")
    head = packets[0]
    if len(head) < 19:
        raise ValueError("short OpusHead")
    channels = head[9]
    pre_skip = struct.unpack_from("<H", head, 10)[0]
    return channels, pre_skip, packets[2:], end_granule


def packet_samples(pkt: bytes) -> int:
    """Samples per channel in one Opus packet (RFC 6716 TOC), as the game's readers count them."""
    if not pkt:
        return 0
    toc = pkt[0]
    cfg = toc >> 3
    c = toc & 3
    if cfg < 12:
        fs = (480, 960, 1920, 2880)[cfg & 3]
    elif cfg < 16:
        fs = (480, 960)[cfg & 1]
    else:
        fs = (120, 240, 480, 960)[cfg & 3]
    nf = 1 if c == 0 else 2 if c < 3 else (pkt[1] & 0x3F if len(pkt) > 1 else 0)
    return fs * nf


def units(pkt: bytes) -> int:
    """Sample units the music tables count a packet in: samples times the Opus stream's channels."""
    return packet_samples(pkt) * (2 if pkt and (pkt[0] & 4) else 1)


def pages(packets: list[bytes]) -> list[tuple[bytes, int]]:
    """Packets into 2 KiB pages: (page bytes padded to 0x800, units before the page's first packet)."""
    out: list[tuple[bytes, int]] = []
    at = 0
    for p in packets:
        if not p or len(p) + 4 > PAGE:
            raise ValueError(f"Opus packet of {len(p)} bytes does not fit a 2 KiB page")
        if not out or len(out[-1][0]) + 2 + len(p) + 2 > PAGE:
            out.append((bytearray(), at))
        pg = out[-1][0]
        pg.extend(struct.pack("<H", len(p)))
        pg.extend(p)
        at += units(p)
    return [(bytes(pg).ljust(PAGE, b"\0"), first) for pg, first in out]


def music_data(packets: list[bytes], block: int = BLOCK) -> tuple[bytes, list[int]]:
    """Blocks of `block` bytes for one channel and the tag 0xA3 table (first unit per block)."""
    if not packets:
        raise ValueError("no audio packets")
    data = bytearray()
    a3: list[int] = []
    pos = 0
    at = 0
    total = len(packets)

    def layout(start: int, k: int) -> list[tuple[bytes, int]]:
        return pages(packets[start:min(start + k, total)])

    def size(l: list[tuple[bytes, int]]) -> int:
        n = len(l)
        return ((24 + 4 * n + PAGE - 1) // PAGE) * PAGE + n * PAGE

    while pos < total:
        most = total - pos
        if size(layout(pos, 1)) >= block:
            raise ValueError(f"one packet does not fit a {block}-byte block")
        lo, hi = 1, most
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if size(layout(pos, mid)) < block:
                lo = mid
            else:
                hi = mid - 1
        l = layout(pos, lo)
        n = min(pos + lo, total) - pos
        u = sum(units(p) for p in packets[pos:pos + n])
        if pos + n == total:
            u -= units(packets[pos + n - 1])
        blk = bytearray(struct.pack("<6I", 0xFFFFFFFF, len(l), 0, u & 0xFFFFFFFF, 0, 0))
        for _, first in l:
            blk.extend(struct.pack("<I", at + first))
        blk.extend(b"\0" * (((len(blk) + PAGE - 1) // PAGE) * PAGE - len(blk)))
        for pg, _ in l:
            blk.extend(pg)
        a3.append(at)
        at += sum(units(p) for p in packets[pos:pos + n])
        pos += n
        if pos < total:
            blk.extend(b"\0" * (block - len(blk)))
        data.extend(blk)
    return bytes(data), a3


def build_awc(opus_path: Path, stream_name: str, extra0: int = 0, unk8: int = 0) -> tuple[bytes, dict]:
    raw = opus_path.read_bytes()
    channels, pre_skip, packets, granule = parse_ogg(raw)
    if channels != 2:
        raise ValueError(f"{opus_path}: {channels} channel(s), stereo required for a radio song")
    if pre_skip != PRE_SKIP:
        raise ValueError(f"{opus_path}: pre-skip {pre_skip}, AWC streams are read with {PRE_SKIP}")
    samples = granule - pre_skip
    if samples <= 0:
        raise ValueError(f"{opus_path}: zero samples")
    cid = stream_id(stream_name)
    data, a3 = music_data(packets)
    total_units = sum(units(p) for p in packets)
    # The header's unit count trims the encoder's trailing padding of the last frame,
    # so packets may hold more units than the header names, never fewer.
    tail_units = units(packets[-1])
    if not (0 <= total_units - samples * 2 <= tail_units):
        raise ValueError(
            f"{opus_path}: packet units {total_units} do not cover header units {samples * 2} "
            f"(trailing padding {total_units - samples * 2} vs last packet {tail_units})"
        )
    if total_units > 0xFFFFFFFF:
        raise ValueError("stream too long")
    nblocks = len(a3)
    if nblocks > 0xFFFFFFFF:
        raise ValueError("too many blocks")
    # header: 0x10 + u16[2] + u32[3] + words[2] + tags[3] = 0x40
    head = bytearray(b"ADAT")
    head.extend(struct.pack("<III", FLAGS, 2, 0x40))
    head.extend(struct.pack("<2H", 0, 3))
    head.extend(struct.pack("<3I", extra0, 0, 0))
    head.extend(struct.pack("<2I", 0x60000000, cid))
    # tags: 0x48 (music header), 0x55 (data), 0xA3 (block table) -- table order as in game banks
    t48_at = len(head)
    head.extend(b"\0" * 8)
    head.extend(b"\0" * 8)
    head.extend(b"\0" * 8)
    assert len(head) == 0x40
    # layout: 0xA3 right after the header, 0x48 after it, 0x55 at the next 16-byte boundary
    a3_off = len(head)
    a3_bytes = b"".join(struct.pack("<I", v) for v in a3)
    head.extend(a3_bytes)
    m48_off = len(head)
    m48 = struct.pack("<3I", nblocks, BLOCK, 1)
    m48 += struct.pack("<IIHHBBH", cid, samples * 2, unk8 & 0xFFFF, 48000, CODEC_OPUS, 2, 0xFFFF)
    head.extend(m48)
    pad = (-len(head)) % 16
    head.extend(b"\0" * pad)
    d55_off = len(head)

    def tag(ty: int, size: int, off: int) -> bytes:
        return struct.pack("<Q", (ty << 56) | ((size & 0x0FFFFFFF) << 28) | (off & 0x0FFFFFFF))

    struct.pack_into("<Q", head, t48_at, (0x48 << 56) | ((len(m48) & 0x0FFFFFFF) << 28) | m48_off)
    struct.pack_into("<Q", head, t48_at + 8, (0x55 << 56) | ((len(data) & 0x0FFFFFFF) << 28) | d55_off)
    struct.pack_into("<Q", head, t48_at + 16, (0xA3 << 56) | ((len(a3_bytes) & 0x0FFFFFFF) << 28) | a3_off)
    out = bytes(head) + data
    info = {
        "stream_name": stream_name,
        "stream_id": f"0x{cid:08x}",
        "samples": samples,
        "duration_ms": round(samples * 1000 / 48000),
        "packets": len(packets),
        "blocks": nblocks,
        "data_bytes": len(data),
        "file_bytes": len(out),
        "header_bytes": d55_off,
        "extra0": f"0x{extra0:08x}",
        "unk8": unk8 & 0xFFFF,
    }
    return out, info


def parse_back(raw: bytes) -> dict:
    """Minimal independent header check of a bank written by build_awc."""
    if raw[:4] != b"ADAT":
        raise ValueError("not ADAT")
    flags, n, end = struct.unpack_from("<III", raw, 4)
    if flags != FLAGS or n != 2:
        raise ValueError("unexpected flags/stream count")
    first = struct.unpack_from("<2H", raw, 0x10)
    extra = struct.unpack_from("<3I", raw, 0x14)
    w0, w1 = struct.unpack_from("<2I", raw, 0x20)
    tags = []
    for i in range(3):
        v = struct.unpack_from("<Q", raw, 0x28 + 8 * i)[0]
        tags.append((v >> 56, (v >> 28) & 0x0FFFFFFF, v & 0x0FFFFFFF))
    if first != (0, 3) or (w0 >> 29) != 3 or (w0 & MASK29) != 0 or (w1 >> 29) != 0:
        raise ValueError("unexpected stream table")
    if end != 0x40:
        raise ValueError("unexpected header end")
    ty = {t[0]: (t[1], t[2]) for t in tags}
    blocks, block, ch = struct.unpack_from("<III", raw, ty[0x48][1])
    cid, ns, unk, rate, codec, cch, tail = struct.unpack_from("<IIHHBBH", raw, ty[0x48][1] + 12)
    a3 = [struct.unpack_from("<I", raw, ty[0xA3][1] + 4 * i)[0] for i in range(ty[0xA3][0] // 4)]
    return {
        "cid": cid, "ns": ns, "unk": unk, "rate": rate, "codec": codec, "channels": cch,
        "blocks": blocks, "block_size": block, "table_channels": ch, "a3": a3,
        "data_size": ty[0x55][0], "data_off": ty[0x55][1], "extra": extra, "stream_word1": w1,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--opus", required=True, type=Path, help="input Ogg Opus file (48 kHz stereo, libopus 20 ms frames)")
    ap.add_argument("--stream", required=True, help="wave stream name; id = joaat(name) & 0x1FFFFFFF")
    ap.add_argument("--out", required=True, type=Path, help="output .awc path")
    ap.add_argument("--extra0", type=lambda s: int(s, 0), default=0, help="first u32 of the flag 0x200000 block (default 0)")
    ap.add_argument("--unk8", type=lambda s: int(s, 0), default=0, help="u16 at +8 of the channel record (default 0)")
    args = ap.parse_args()
    raw, info = build_awc(args.opus, args.stream, args.extra0, args.unk8)
    back = parse_back(raw)
    if back["cid"] != stream_id(args.stream):
        raise SystemExit("internal error: stream id mismatch")
    if back["codec"] != CODEC_OPUS or back["channels"] != 2 or back["rate"] != 48000:
        raise SystemExit("internal error: channel record mismatch")
    if back["blocks"] != info["blocks"] or back["ns"] != info["samples"] * 2:
        raise SystemExit("internal error: block/units mismatch")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(raw)
    print(json.dumps({"out": str(args.out), **info}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
